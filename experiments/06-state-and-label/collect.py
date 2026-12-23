
"""S06 collection harness. Offline validation by default; live requires --execute.
The CLI is a remote inference client. Use an authenticated installation, not credentials in this repo."""
import argparse, concurrent.futures as cf, datetime as dt, hashlib, json, os, re, subprocess, time
from pathlib import Path
from zoneinfo import ZoneInfo
MODEL='gpt-6.3-astra'
FLAGS=['exec','--ephemeral','--ignore-user-config','--no-subagents','--disable','shell_tool','--disable','unified_exec','--disable','plugins','-c','web_search="disabled"','-c','model_reasoning_effort="low"','-m',MODEL,'--sandbox','read-only','--skip-git-repo-check','--json']
BLOCK={'auth','quota','rate','unsupported','reroute','tool'}
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def decode_cli(stdout,stderr,rc):
    result={'status':'error','raw':None,'thread':None}
    diag=(stdout+' '+stderr).lower()
    if rc!=0:
        patterns=[('quota',r'usage limit|insufficient_quota|out of credits|limit reached|exceeded your quota'),('rate',r'too many requests|rate limit|http 429'),('auth',r'unauthorized|authentication failed|not logged in'),('unsupported',r'not supported|not available for|model does not exist|not have access|unsupported model|invalid model')]
        for v,p in patterns:
            if re.search(p,diag):result['status']=v;return result
        return result
    if re.search(r'model has been changed|switched to model|falling back to model|routed to a different model|model was changed',diag):result['status']='reroute';return result
    try:events=[json.loads(i) for i in stdout.splitlines() if i.strip()]
    except ValueError:return result
    threads=[e['thread_id'] for e in events if e.get('type')=='thread.started']
    turns=[e for e in events if e.get('type')=='turn.completed']
    items=[e.get('item',{}) for e in events if e.get('type')=='item.completed']
    messages=[x.get('text') for x in items if x.get('type')=='agent_message']
    types=[x.get('type') for x in items if x.get('type') not in ('agent_message','reasoning')]
    result.update(thread=threads[0] if len(threads)==1 else None,raw=messages[0] if len(messages)==1 else None,items=types)
    if any(e.get('type') in ('error','turn.failed') for e in events) or 'error' in types:
        result['status']='event_error';return result
    if types:result['status']='tool';return result
    if len(threads)!=1 or len(turns)!=1:return result
    if len(messages)!=1 or not isinstance(messages[0],str):result['status']='invalid_format';return result
    result.update(status='ok',usage=turns[0].get('usage'))
    return result
def trial(p,cli,cwd):
    t=time.monotonic(); utc=now()
    try:
        proc=subprocess.run([cli,*FLAGS,'-C',str(cwd),p['prompt']],stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=85)
        r=decode_cli(proc.stdout,proc.stderr,proc.returncode)
        r['exit_code']=proc.returncode
    except subprocess.TimeoutExpired:r={'status':'timeout','raw':None,'thread':None}
    except OSError:r={'status':'error','raw':None,'thread':None,'error_class':'OSError'}
    return {**r,'id':p['id'],'started_utc':utc,'elapsed_s':round(time.monotonic()-t,3)}
def atomic(path,content):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(content,ensure_ascii=False,indent=2));tmp.rename(path)
def run(args,plan):
    root=args.run_dir.resolve()
    cfg=json.loads((root/'schedule.json').read_text())
    slot=cfg['windows'][args.block-1]
    assert slot['block']==args.block
    assert cfg['plan_sha256']==digest(args.plan), 'The frozen plan changed'
    assert cfg['collector_sha256']==digest(Path(__file__)), 'Collector changed'
    assert cfg['model']==MODEL
    assert cfg['flags']==FLAGS
    current=dt.datetime.now(dt.timezone.utc)
    assert dt.datetime.fromisoformat(slot['start'])<=current<dt.datetime.fromisoformat(slot['latest_start']),'outside frozen start window'
    version=subprocess.check_output([args.cli,'--version'],text=True,timeout=15).strip()
    if version!=cfg['cli_version']:raise SystemExit(f'CLI version differs; do not silently resume: {version}')
    if (root/'STOP').exists():raise SystemExit('Study paused due to prior transport/config deviation or user stop')
    rows=[p for p in plan if p['block']==args.block];assert len(rows)==62
    bdir=root/f'block-{args.block:02d}';bdir.mkdir(exist_ok=False)
    empty=bdir/'empty';empty.mkdir()
    atomic(bdir/'meta.json',dict(block=args.block,version=version,model=MODEL,flags=FLAGS,started_utc=now(),plan_sha256=cfg['plan_sha256'],collector_sha256=cfg['collector_sha256']))
    seen=set()
    for path in root.glob('block-*/responses.jsonl'):
        for line in path.read_text().splitlines():
            row=json.loads(line)
            if row.get('thread'):seen.add(row['thread'])
    pending={}; done=[]; next_launch=0.; cursor=0; stopped=None
    with (bdir/'responses.jsonl').open('x') as out, cf.ThreadPoolExecutor(4) as pool:
        while pending or (not stopped and cursor<len(rows)):
            if (root/'STOP').exists():stopped=stopped or 'stop_requested'
            if not stopped and cursor<len(rows) and len(pending)<4 and time.monotonic()>=next_launch:
                p=rows[cursor];cursor+=1
                pending[pool.submit(trial,p,args.cli,empty)]=p['id']
                next_launch=time.monotonic()+1.08
            if not pending:
                time.sleep(min(.2,max(0.,next_launch-time.monotonic())));continue
            timeout=max(.02,next_launch-time.monotonic()) if not stopped and cursor<len(rows) and len(pending)<4 else None
            for f in cf.wait(pending,timeout=timeout,return_when=cf.FIRST_COMPLETED)[0]:
                r=f.result();assert r['id']==pending.pop(f)
                if r.get('thread') in seen:r.update(status='duplicate_session')
                if r.get('thread'):seen.add(r['thread'])
                done.append(r);out.write(json.dumps(r,ensure_ascii=False)+'\n');out.flush()
                if r['status'] in BLOCK or r['status']=='duplicate_session':stopped=stopped or r['status']
                if sum(x['status'] in ('event_error','error','timeout') for x in done)>=10:stopped=stopped or 'transport_errors'
    if stopped:(root/'STOP').write_text(stopped+'\n')
    atomic(bdir/'completed.json',dict(planned=len(rows),attempted=len(done),status_counts=dict(__import__('collections').Counter(r['status'] for r in done)),stop=stopped,finished_utc=now()))
    print((bdir/'completed.json').read_text())
def test(plan):
    assert len(plan)==496 and len(set(p['id'] for p in plan))==496
    assert all(sum(p['block']==b for p in plan)==62 for b in range(1,9))
    data=[{'type':'thread.started','thread_id':'fixture'}, {'type':'item.completed','item':{'type':'agent_message','text':'B'}},{'type':'turn.completed','usage':{}}]
    s='\n'.join(json.dumps(x) for x in data)
    assert decode_cli(s,'',0)['status']=='ok'
    assert decode_cli(s,'',0)['raw']=='B'
    assert decode_cli(s+'\n'+json.dumps({'type':'error'}),'',0)['status']=='event_error'
    assert decode_cli(s,'falling back to model x',0)['status']=='reroute'
    assert decode_cli('', 'usage limit',1)['status']=='quota'
    assert decode_cli(s+'\n'+json.dumps({'type':'item.completed','item':{'type':'command_execution'}}),'',0)['status']=='tool'
    print('Offline validation OK: 496 planned trials; CLI parser fixture tests passed; no inference calls.')
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--plan',type=Path,default=Path(__file__).with_name('plan.json'))
    a.add_argument('--run-dir',type=Path);a.add_argument('--block',type=int,choices=range(1,9))
    a.add_argument('--cli',default='codex');a.add_argument('--execute',action='store_true')
    args=a.parse_args();plan=json.loads(args.plan.read_text())['rows'];test(plan)
    if args.execute:
        if args.run_dir is None or args.block is None:a.error('Explicit run directory and block required')
        run(args,plan)
if __name__=='__main__':main()

