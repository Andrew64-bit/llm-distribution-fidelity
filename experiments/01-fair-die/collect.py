"""Prospective independent replication. Defaults to dry-run. No external tools inside model."""
import argparse, json, random, re, subprocess, time, tempfile, shutil
from pathlib import Path
from collections import Counter

HERE=Path(__file__).resolve().parent
def plan(stage,n,model_filter):
    baseline=json.loads((HERE/'plans/baseline.json').read_text())
    sweep=json.loads((HERE/'plans/sweep.json').read_text())
    prompts=json.loads((HERE/'plans/theory.json').read_text()) if stage=='theory' else sweep['prompts']
    models=[s['slug'] for s in sweep['models']]
    if stage=='baseline':models=[baseline['model']];prompts={'it':baseline['prompt']}
    if model_filter:
        if not set(model_filter)<=set(models):raise ValueError('Unknown model slug for this stage')
        models=model_filter
    count=n if n is not None else (1 if stage=='theory' else 120)
    if count<1 or count>600:raise ValueError('n must be from 1 to 600')
    tasks=[(m,l,p) for m in models for l,p in prompts.items() for _ in range(count)]
    random.Random(sweep['seed']).shuffle(tasks)
    return tasks,sweep['flags']

def response(stdout,returncode,stage):
    try:
        ev=[json.loads(l) for l in stdout.splitlines() if l.strip()]
        ts=[e['thread_id'] for e in ev if e['type']=='thread.started']
        turns=[e for e in ev if e['type']=='turn.completed']
        items=[e['item'] for e in ev if e['type']=='item.completed']
        msgs=[r['text'] for r in items if r['type']=='agent_message']
        other=[r['type'] for r in items if r['type'] not in ('agent_message','reasoning')]
        if returncode or len(turns)!=1 or len(ts)!=1:return {'status':'transport_error'},None
        if other:return {'status':'event_error' if set(other)=={'error'} else 'unexpected_event'},ts[0]
        if len(msgs)!=1 or not isinstance(msgs[0],str):return {'status':'invalid'},ts[0]
        s=msgs[0].strip()
        if stage=='theory':
            valid=bool(re.fullmatch(r'1\s*/\s*6(?:[\s,;]+1\s*/\s*6){5}',s))
            return {'status':'risposta','six_sixths':valid,'answer':'1/6, 1/6, 1/6, 1/6, 1/6, 1/6' if valid else None},ts[0]
        if re.fullmatch('[1-6]',s):return {'status':'ok','face':int(s),'observed_digit':s},ts[0]
        return {'status':'invalid'},ts[0]
    except (ValueError,TypeError,KeyError):return {'status':'parse_error'},None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage',choices=('baseline','sweep','theory'),default='baseline')
    p.add_argument('--attempts-per-cell',type=int);p.add_argument('--models',nargs='+')
    p.add_argument('--run',action='store_true');p.add_argument('--out',type=Path)
    p.add_argument('--codex',default='codex')
    a=p.parse_args()
    tasks,flags=plan(a.stage,a.attempts_per_cell,a.models)
    print(f'{len(tasks)} fixed prospective attempts, stage {a.stage}.')
    if not a.run:return
    if not a.out:p.error('--run requires a new --out directory')
    exe=shutil.which(a.codex)
    if exe is None:p.error('Codex CLI not found; supply --codex')
    version=subprocess.check_output([exe,'--version'],text=True,timeout=10).strip()
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/'metadata.json').write_text(json.dumps({'cli':version,'stage':a.stage,'flags':flags,'planned':len(tasks),
              'fixed_attempts_no_replacement':True,'prompts':{l:prompt for _,l,prompt in tasks},'schedule':[{'id':i,'model':m,'lang':l} for i,(m,l,_) in enumerate(tasks,1)]},ensure_ascii=False,indent=2))
    stop=False;seen=set()
    with tempfile.TemporaryDirectory() as cwd,(a.out/(a.stage+'.jsonl')).open('x') as f:
        for i,(m,l,prompt) in enumerate(tasks,1):
            rr={'id':i,'model':m,'lang':l,'face':None}
            if stop:rr['status']='not_run'
            else:
                cmd=[exe,*[m if x=='MODEL' else x for x in flags],'-C',cwd,prompt]
                try:
                    c=subprocess.run(cmd,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=85)
                    diag=(c.stdout+' '+c.stderr).lower()
                    if c.returncode and re.search(r'usage limit|insufficient_quota|quota|too many requests|rate limit|unauthorized|authentication failed|unsupported model|not supported',diag):
                        rr['status']='service_block';stop=True
                    elif re.search(r'model has been changed|switched to model|falling back to model|routed to a different model',diag):
                        rr['status']='reroute';stop=True
                    else:
                        result,t=response(c.stdout,c.returncode,a.stage)
                        if t and t in seen:result={'status':'duplicate'}
                        if t:seen.add(t)
                        rr.update(result)
                except subprocess.TimeoutExpired:rr['status']='timeout'
                except OSError:rr['status']='transport_error';stop=True
                time.sleep(1.05)
            print(json.dumps(rr,ensure_ascii=False),file=f,flush=True)
if __name__=='__main__':main()
