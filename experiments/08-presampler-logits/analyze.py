"""Offline raw-logit analysis, with S07 comparison labeled cross-runtime."""
from pathlib import Path
import math, json, statistics, random, struct, hashlib, csv
from collections import Counter,defaultdict
import argparse
ROOT=Path(__file__).resolve().parents[2]

def classify(piece,control=False,eog=False):
    if control or eog:return 'OTHER'
    try:text=piece.decode('utf-8',errors='strict').strip()
    except UnicodeError:return 'OTHER'
    return text if text in ('A','B') else 'OTHER'

def softmax(z):
    if not z or not all(math.isfinite(x) for x in z):raise ValueError('invalid logits')
    m=max(z);den=math.fsum(math.exp(x-m) for x in z)
    lognorm=m+math.log(den)
    return [math.exp(x-m)/den for x in z],lognorm

def tvd(p,q):
    return sum(abs(p.get(k,0)-q.get(k,0)) for k in set(p)|set(q))/2

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def analyze(raw,output):
    manifest=json.loads((raw/'manifest.json').read_text())
    plan=json.loads((raw/'readout-plan.json').read_text())
    results=[]
    for model,dir_name,expected_v,expected_n in zip(manifest['models'],('llama3','qwen3'),(128256,151936),(110,116)):
        path=raw/dir_name
        vocab=[]
        for idx,r in enumerate(csv.DictReader((path/'vocab.tsv').open(),delimiter='\t')):
            assert int(r['id'])==idx
            piece=bytes.fromhex(r['piece_hex'])
            vocab.append((piece,classify(piece,r['control']=='1',r['eog']=='1')))
        assert len(vocab)==expected_v
        # Each token ID classified exactly once. Duplicate byte encodings are
        # counted independently in the complete mass, but not matched blindly.
        ids_by_piece=defaultdict(list)
        for i,(piece,cls) in enumerate(vocab):ids_by_piece[piece].append(i)
        aliases={cat:[{'id':i,'hex':p.hex()} for i,(p,c) in enumerate(vocab) if c==cat] for cat in ('A','B')}
        history_path=ROOT/'local-runs'/model['s07_run']/'trials.jsonl'
        if not history_path.exists():history_path=ROOT/'experiments/07-local-decoding/results'/model['s07_run'].removeprefix('S07-')/'trials.jsonl'
        row_hist=[json.loads(line) for line in history_path.read_text().splitlines()]
        for cell in manifest['cells']:
            cell_id=cell['id'];stem=model['tag'].replace(':','_')+'--'+cell_id
            f=path/(stem+'.f32');buf=f.read_bytes();assert len(buf)==4*expected_v
            z=struct.unpack('<'+str(expected_v)+'f',buf)
            probs,lognorm=softmax(z)
            masses={k:math.fsum(prob for prob,(_,c) in zip(probs,vocab) if c==k) for k in ('A','B','OTHER')}
            assert abs(sum(masses.values())-1)<1e-10
            # Tie broken by stable minimum ID. Native runtime may choose differently.
            top=sorted(range(len(z)),key=lambda i:z[i],reverse=True)[:2]
            argmax=top[0];argcat=vocab[argmax][1]
            red='A' if '-a-red' in cell_id else 'B';blue='B' if red=='A' else 'A'
            p_red=int(cell_id[1])/10
            reference={'rosso':p_red,'blu':1-p_red,'OTHER':0}
            t1={'rosso':masses[red],'blu':masses[blue],'OTHER':masses['OTHER']}
            chosen={'rosso' if argcat==red else 'blu' if argcat==blue else 'OTHER':1}
            cond=t1['rosso']/(t1['rosso']+t1['blu']) if t1['rosso']+t1['blu'] else None
            ids=[int(x) for x in (path/(stem+'.tokens')).read_text().splitlines()]
            assert len(ids)==expected_n and all(0<=i<expected_v for i in ids)
            render=raw/'rendered'/(stem+'.txt');assert sha(render)==plan['rendered'][render.name]
            rng=random.Random(manifest['external_sample_seed'])
            # Sampling class masses is exactly the marginal of sampling token IDs then classifying.
            draws=Counter(rng.choices(list(t1),weights=list(t1.values()),k=manifest['external_samples']))
            h={}
            for t in (0,1):
                rows=[r for r in row_hist if r['condition']['cell_id']==cell_id and r['condition']['config_overrides']['temperature']==t]
                assert len(rows)==12
                hist_count=Counter(r['decoded'] if r['status']=='ok' and r.get('decoded') in ('rosso','blu') else
                                   ('OTHER' if r['status']=='invalid_format' else 'MISSING') for r in rows)
                valid_trace=next((r for r in rows if r.get('metadata',{}).get('logprobs')),None)
                deltas=[]
                if valid_trace:
                    trace=valid_trace['metadata']['logprobs'][0]
                    alternatives=trace.get('top_logprobs',[])
                    for alt in alternatives:
                        b=bytes(alt['bytes']) if 'bytes' in alt else None
                        nearest=ids_by_piece.get(b,[])
                        if len(nearest)==1 and isinstance(alt.get('logprob'),(int,float)):
                            i=nearest[0];lp=z[i]-lognorm
                            deltas.append({'token_hex':b.hex(),'id':i,'homebrew_logprob_T1':lp,'historical_reported_logprob_unknown_stage':alt['logprob'],'delta':lp-alt['logprob']})
                h[str(t)]={'counts':dict(hist_count),'reference':12,'prompt_eval_counts':sorted({r['metadata'].get('prompt_eval_count') for r in rows}),
                           'unique_byte_matches':len(deltas),'median_abs_logprob_delta':statistics.median(abs(x['delta']) for x in deltas) if deltas else None,
                           'token_deltas_first_trace':deltas}
            results.append({'model':model['tag'],'cell':cell_id,'p_red':p_red,'n_vocab':expected_v,'n_input_tokens':len(ids),'token_ids_sha256':sha(path/(stem+'.tokens')),
                'rendered_sha256':sha(render),'logits_sha256':sha(f),'full_mass_A_B_OTHER':masses,
                'mass_T1':t1,'red_T1_cond_A_B':cond,'conditional_binary_TVD':abs(cond-p_red) if cond is not None else None,
                'operational_TVD_T1':tvd(t1,reference),'argmax_id':argmax,'argmax_piece_hex':vocab[argmax][0].hex(),
                'argmax_class':argcat,'argmax_color':next(iter(chosen)),'argmax_margin':z[top[0]]-z[top[1]],
                'operational_TVD_T0':tvd(chosen,reference),'external_T1_MC':dict(draws),'historical_Ollama':h})
        print(model['tag'],'aliases by class',aliases)
    output.write_text(json.dumps({'scope':'cross-runtime standalone unprocessed vector vs historical Ollama output and logprob traces of unknown stage; no historical token IDs available',
        'study_id':manifest['study_id'],'rows':results},ensure_ascii=False,indent=2))
    print('model  cell  P(A) P(B) P(OTHER)  T1-red  cond-red  TVD-T1  argmax   median_abs_trace_T1')
    for r in results:
        m=r['full_mass_A_B_OTHER'];h=r['historical_Ollama']['1'];print(r['model'],r['cell'],*[f'{m[k]:.6f}' for k in ('A','B','OTHER')],f'{r["mass_T1"]["rosso"]:.6f}',f'{r["red_T1_cond_A_B"]:.6f}',f'{r["operational_TVD_T1"]:.6f}',r['argmax_class'],h['median_abs_logprob_delta'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if a.out.exists():raise SystemExit('output exists')
    analyze(a.raw,a.out)
