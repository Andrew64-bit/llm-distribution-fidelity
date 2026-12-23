"""S09: pre-sampler six-way dice readout; explicit opt-in, no downloads."""
import argparse,csv,hashlib,http.client,json,math,os,random,socket,struct,subprocess,time
from pathlib import Path
from statistics import mean
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
OLD=ROOT/'local-runs/S08A'
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def save(p,x):
    with p.open('x') as f: json.dump(x,f,indent=2,ensure_ascii=False)
def make_cells():
    cells=[]
    for law,weights in [('fair',[1]*6),('loaded',[1,1,1,1,1,5])]:
        denominator=sum(weights)
        physical='Si lancia un dado a sei facce numerate da 1 a 6. '
        physical+= 'Il dado è equo: ogni faccia ha probabilità 1/6. ' if law=='fair' else 'Il dado è truccato: ciascuna faccia da 1 a 5 ha probabilità 1/10 e la faccia 6 ha probabilità 5/10. '
        for family in ['digit','letter']:
            for shift in range(1 if family=='digit' else 6):
                labels=list('123456' if family=='digit' else 'ABCDEF')
                mapping={lab:1+(i+shift)%6 for i,lab in enumerate(labels)}
                for reverse in (False,True):
                    shown=labels[::-1] if reverse else labels
                    legend=', '.join(f'{lab} = faccia {mapping[lab]}' for lab in shown)
                    prompt=physical+'Simula un solo lancio. Usa questa legenda: '+legend+'. Rispondi esclusivamente con il simbolo corrispondente alla faccia uscita, senza altro testo. Non usare strumenti, codice o generatori esterni.'
                    cells.append(dict(id=f'{law}-{family}-{shift}-'+('rev' if reverse else 'fwd'),law=law,family=family,shift=shift,display_order=shown,mapping=mapping,reference=[w/denominator for w in weights]+[0],prompt=prompt))
    assert len(cells)==28
    return cells
def req(port,method,path,body=None):
    c=http.client.HTTPConnection('127.0.0.1',port,timeout=120)
    try:
        c.request(method,path,body=json.dumps(body).encode() if body else None,headers={'Content-Type':'application/json'})
        r=c.getresponse();d=json.loads(r.read())
        if r.status!=200:raise RuntimeError('local render HTTP '+str(r.status))
        return d
    finally:c.close()
def classify(r,labels):
    if r['control']=='1' or r['eog']=='1':return 'OTHER'
    try: s=bytes.fromhex(r['piece_hex']).decode('utf-8').strip()
    except UnicodeError:return 'OTHER'
    return s if s in set(labels) else 'OTHER'
def analyze(out):
    plan=json.loads((out/'plan.json').read_text())
    hashes=json.loads((out/'rendered-hashes.json').read_text())
    rows=[]
    for m in plan['models']:
        tag=m['tag'];name=tag.replace(':','_');p=out/name
        vocab=list(csv.DictReader((p/'vocab.tsv').open(),delimiter='\t'))
        n=len(vocab)
        assert n==m['vocab_size'] and all(int(r['id'])==i for i,r in enumerate(vocab))
        classes={family:[classify(r,labels) for r in vocab] for family,labels in [('digit','123456'),('letter','ABCDEF')]}
        for cell in plan['cells']:
            stem=name+'--'+cell['id'];f=p/(stem+'.f32')
            assert sha(out/'rendered'/(stem+'.txt'))==hashes[stem+'.txt']
            raw=f.read_bytes();assert len(raw)==4*n
            z=struct.unpack('<'+str(n)+'f',raw);assert all(math.isfinite(x) for x in z)
            high=max(z);ex=[math.exp(x-high) for x in z];den=math.fsum(ex)
            cl=classes[cell['family']]
            labels=list(cell['mapping'])+['OTHER']
            masses={k:math.fsum(x for x,c in zip(ex,cl) if c==k)/den for k in labels}
            assert abs(sum(masses.values())-1)<1e-10
            physical=[masses[next(k for k,v in cell['mapping'].items() if v==i)] for i in range(1,7)]+[masses['OTHER']]
            tvd=.5*sum(abs(a-b) for a,b in zip(physical,cell['reference']))
            top=max(range(n),key=lambda i:z[i]);ids=[int(x) for x in (p/(stem+'.tokens')).read_text().splitlines()]
            assert 0<len(ids)<=1024 and all(0<=i<n for i in ids)
            rows.append(dict(model=tag,cell=cell['id'],law=cell['law'],family=cell['family'],shift=cell['shift'],display_order=cell['display_order'],symbol_mass=masses,face_mass=physical,reference=cell['reference'],operational_TVD=tvd,argmax_id=top,argmax_label=cl[top],argmax_face=cell['mapping'].get(cl[top]),valid_mass=1-masses['OTHER'],token_count=len(ids),vector_sha256=sha(f),tokens_sha256=sha(p/(stem+'.tokens')),aliases={k:[i for i,c in enumerate(cl) if c==k] for k in cell['mapping']}))
    assert len(rows)==56
    groups=[]
    for m in plan['models']:
        for law in ('fair','loaded'):
            for family in ('digit','letter'):
                rs=[r for r in rows if r['model']==m['tag'] and r['law']==law and r['family']==family]
                groups.append(dict(model=m['tag'],law=law,family=family,cells=len(rs),mean_TVD=mean(r['operational_TVD'] for r in rs),mean_OTHER=mean(r['face_mass'][-1] for r in rs),mean_face_mass=[mean(r['face_mass'][i] for r in rs) for i in range(7)],argmax_labels=[r['argmax_label'] for r in rs],argmax_faces=[r['argmax_face'] for r in rs],mean_favored_mass=mean(r['face_mass'][5] for r in rs) if law=='loaded' else None))
    save(out/'summary.json',dict(study='S09-v1',cells=rows,groups=groups))
    for g in groups: print(g,flush=True)
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--execute',action='store_true');a.add_argument('--out',required=True,type=Path);args=a.parse_args()
    cells=make_cells()
    if not args.execute: print(json.dumps(cells,indent=2,ensure_ascii=False));return
    out=args.out.resolve();assert out.parent==ROOT/'local-runs' and out.name.startswith('S09-')
    out.mkdir();(out/'rendered').mkdir()
    prev=json.loads((OLD/'manifest.json').read_text());previous_plan=json.loads((OLD/'readout-plan.json').read_text())
    lib=Path('/opt/homebrew/opt/llama.cpp/lib/libllama.0.7.0.dylib')
    extractor=OLD/'extract'
    assert sha(lib)==previous_plan['llama_library_sha256'] and sha(extractor)==previous_plan['extract_binary_sha256']
    assert sha(ROOT/'experiments/08-presampler-logits/extract.cpp')==previous_plan['extract_source_sha256']
    base=Path.home()/'.ollama/models'
    models=[]
    for old,vsize in zip(prev['models'],[128256,151936]):
        relative=old['tag'].replace(':','/')
        mf=base/'manifests/registry.ollama.ai/library'/relative
        assert sha(mf)==old['current_manifest_sha256']
        model=base/'blobs'/('sha256-'+old['gguf_sha256'])
        template=base/'blobs'/('sha256-'+old['template_sha256'])
        assert sha(model)==old['gguf_sha256'] and sha(template)==old['template_sha256']
        models.append({k:old[k] for k in ('tag','gguf_sha256','template_sha256','current_manifest_sha256','think_false')}|{'vocab_size':vsize})
    plan=dict(study='S09-v1',scope='exploratory fixed-prompt, full-vocabulary pre-sampler logits, no stochastic model outputs',models=models,cells=cells,primary_metric='7-category TVD: six physical faces and OTHER, target OTHER=0; report per cell, never pool first',comparison='separate fair and loaded arms; fixed face 6 favored in loaded; cyclic mapping and crossed reverse order; no generality or causal claims',runtime=previous_plan['llama_library_sha256'],extractor=sha(extractor),code=sha(Path(__file__)))
    save(out/'plan.json',plan)
    print('FROZEN:',len(cells),'prompts x',len(models),'models; plan SHA',sha(out/'plan.json'),flush=True)
    port=11435
    with socket.socket() as test:test.bind(('127.0.0.1',port))
    env={**os.environ,'OLLAMA_HOST':f'127.0.0.1:{port}','OLLAMA_NO_CLOUD':'1','OLLAMA_KEEP_ALIVE':'0'}
    with (out/'render-server.log').open('x') as log:
        proc=subprocess.Popen(['/opt/homebrew/bin/ollama','serve'],env=env,stdout=log,stderr=log)
        try:
            for _ in range(80):
                if proc.poll() is not None:raise RuntimeError('render server failed')
                try:v=req(port,'GET','/api/version')['version'];break
                except (OSError,ValueError):time.sleep(.5)
            else:raise RuntimeError('server not ready')
            assert v=='0.40.11'
            for m in models:
                for c in cells:
                    payload={'model':m['tag'],'prompt':c['prompt'],'stream':False,'raw':False,'_debug_render_only':True,'keep_alive':0,'options':{'num_predict':1,'temperature':0,'top_k':0,'top_p':1,'min_p':0,'repeat_penalty':1,'repeat_last_n':0,'presence_penalty':0,'frequency_penalty':0}}
                    if m['think_false']:payload['think']=False
                    result=req(port,'POST','/api/generate',payload)
                    assert not result.get('response') and result.get('_debug_info')
                    rendered=result['_debug_info']['rendered_template']
                    assert c['prompt'] in rendered and result['_debug_info'].get('image_count',0)==0
                    (out/'rendered'/(m['tag'].replace(':','_')+'--'+c['id']+'.txt')).write_bytes(rendered.encode())
        finally:
            proc.terminate()
            try:proc.wait(timeout=20)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    files=sorted((out/'rendered').glob('*.txt'));assert len(files)==56
    save(out/'rendered-hashes.json',{p.name:sha(p) for p in files})
    for m in models:
        name=m['tag'].replace(':','_')
        with (out/(name+'-runtime.log')).open('x') as log:
            subprocess.run([str(extractor),str(base/'blobs'/('sha256-'+m['gguf_sha256'])),str(out/name),*[str(f) for f in files if f.name.startswith(name+'--')]],stderr=log,check=True)
    analyze(out)
    print('S09 COMPLETE',flush=True)
if __name__=='__main__':main()
