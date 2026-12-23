"""Freeze S08A requests and retrieve rendered bytes, no inference requests."""
from pathlib import Path
import os,json,hashlib,subprocess,http.client,time,socket
ROOT=Path(__file__).resolve().parents[2]
DIR=Path(os.environ.get('S08_OUTPUT',str(ROOT/'local-runs/S08A'))).resolve()
OUT=DIR/'rendered'
MANIFEST=DIR/'manifest.json'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def req(port,method,path,body=None):
 c=http.client.HTTPConnection('127.0.0.1',port,timeout=240)
 try:
  c.request(method,path,body=json.dumps(body).encode() if body else None,headers={'Content-Type':'application/json'})
  r=c.getresponse();d=json.loads(r.read())
  if r.status!=200:raise RuntimeError('local render HTTP '+str(r.status))
  return d
 finally:c.close()
def main():
 plan_path=ROOT/'experiments/07-local-decoding/plan.json'
 plan=json.loads(plan_path.read_text())
 prompts={x['cell_id']:x['prompt'] for x in plan['rows']}
 assert len(prompts)==6 and all(prompts[x['cell_id']]==x['prompt'] for x in plan['rows'])
 models=[]
 base=Path.home()/'.ollama/models'
 for tag,manifest_path,history in [('llama3:latest','llama3/latest','S07-llama3'),('qwen3:8b','qwen3/8b','S07-qwen3')]:
  mf=base/'manifests/registry.ollama.ai/library'/manifest_path
  m=json.loads(mf.read_bytes())
  layer=next(x for x in m['layers'] if x['mediaType']=='application/vnd.ollama.image.model')
  t=next(x for x in m['layers'] if x['mediaType']=='application/vnd.ollama.image.template')
  model=base/'blobs'/layer['digest'].replace(':','-')
  template=base/'blobs'/t['digest'].replace(':','-')
  history_dir=ROOT/'local-runs'/history
  if not (history_dir/'metadata.json').exists():history_dir=ROOT/'experiments/07-local-decoding/results'/history.removeprefix('S07-')
  expected=json.loads((history_dir/'metadata.json').read_text())['probe']['metadata']
  if sha(mf)!=expected['model_digest']:
   pin=base/'blobs'/('sha256-'+expected['model_digest'])
   assert sha(pin)==expected['model_digest']
   historical=json.loads(pin.read_bytes())
   assert all(x in m['layers'] for x in historical['layers'])
  assert sha(template)==expected['template_sha256']
  assert model.stat().st_size==layer['size']
  assert sha(model)==layer['digest'].split(':')[1]
  models.append({'tag':tag,'historical_manifest_sha256':expected['model_digest'],'current_manifest_sha256':sha(mf),'gguf_sha256':layer['digest'].split(':')[1],
        'template_sha256':expected['template_sha256'],'gguf':str(model),'think_false':tag.startswith('qwen'),'s07_run':history})
 manifest={'study_id':'S08A-v1','source_plan_sha256':sha(plan_path),'scope':'12 prompt-model evaluations; render only with historical Ollama, then raw logits separate llama.cpp',
    'models':models,'cells':[{'id':k,'prompt':v,'prompt_sha256':hashlib.sha256(v.encode()).hexdigest()} for k,v in sorted(prompts.items())],
    'classification':'strict UTF-8 token_to_piece(special=false,lstrip=0): .strip() == A/B, control/EOG/invalid/otherwise OTHER; no masking',
    'expected_runtime':'Homebrew llama.cpp 0.7.0 build 11669 commit 620d2225c; different from bundled 9ff0d7e90',
    'outputs':'full raw float32 little-endian vector indexed by token ID, token pieces, token IDs, class masses, argmax; T0/T1 standalone only',
    'external_sample_seed':80622,'external_samples':10000}
 if MANIFEST.exists():assert manifest==json.loads(MANIFEST.read_text()), 'frozen manifest differs'
 else:MANIFEST.write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
 OUT.mkdir(exist_ok=True)
 port=11435
 with socket.socket() as test:test.bind(('127.0.0.1',port))
 env={**os.environ,'OLLAMA_HOST':f'127.0.0.1:{port}','OLLAMA_NO_CLOUD':'1','OLLAMA_KEEP_ALIVE':'0'}
 with (DIR/'render-server.log').open('a') as log:
  proc=subprocess.Popen(['/opt/homebrew/bin/ollama','serve'],env=env,stdout=log,stderr=log)
  try:
   for _ in range(60):
    if proc.poll() is not None:raise RuntimeError('server failed')
    try:
     version=req(port,'GET','/api/version')['version'];break
    except (OSError,ValueError):time.sleep(.5)
   else:raise RuntimeError('server not ready')
   assert version=='0.40.11'
   for model in models:
    k=model['tag'].replace(':','_')
    for cell in manifest['cells']:
     payload={'model':model['tag'],'prompt':cell['prompt'],'stream':False,'raw':False,'_debug_render_only':True,'keep_alive':0,
              'options':{'num_predict':1,'temperature':0,'top_k':0,'top_p':1,'min_p':0,'repeat_penalty':1,'repeat_last_n':0,'presence_penalty':0,'frequency_penalty':0}}
     if model['think_false']:payload['think']=False
     result=req(port,'POST','/api/generate',payload)
     assert not result.get('response') and result.get('_debug_info'), 'expected render only'
     rendered=result['_debug_info']['rendered_template']
     assert cell['prompt'] in rendered and result['_debug_info'].get('image_count',0)==0
     f=OUT/(k+'--'+cell['id']+'.txt');f.write_bytes(rendered.encode()) if not f.exists() else None
     assert f.read_bytes()==rendered.encode()
     print(f.name,len(rendered.encode()),hashlib.sha256(rendered.encode()).hexdigest(),flush=True)
  finally:
   proc.terminate()
   try:proc.wait(timeout=20)
   except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=='__main__':main()
