#!/usr/bin/env python3
"""Explicit opt-in backend-neutral collection. Dry-run is offline and side-effect-free."""
import argparse, importlib, json, math, re, time
from urllib.parse import urlsplit
from pathlib import Path
from collections import Counter
from benchcore.contracts import parse,BLOCK,OPTIONS,STATUSES
from benchcore.plans import load_plan

HERE=Path(__file__).resolve().parent
def read_args(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plan',type=Path,required=True)
    p.add_argument('--backend',choices=['codex','api','ollama'],required=True)
    p.add_argument('--model',required=True)
    p.add_argument('--execute',action='store_true')
    p.add_argument('--out',type=Path)
    p.add_argument('--replication-id')
    p.add_argument('--base-url')
    p.add_argument('--api-key-env')
    p.add_argument('--allow-api',action='store_true')
    p.add_argument('--codex-path')
    p.add_argument('--timeout-s',type=float,default=85)
    p.add_argument('--pause-s',type=float,default=1.05)
    p.add_argument('--root-seed',type=int,default=221206)
    p.add_argument('--decoder-seed',action='store_true')
    p.add_argument('--allow-plan-options',action='store_true')
    p.add_argument('--supported-options',nargs='*',default=[])
    p.add_argument('--max-tokens-field',choices=['max_tokens','max_completion_tokens'])
    p.add_argument('--require-model-match',action=argparse.BooleanOptionalAction,default=None)
    for key in ('temperature','top_p','min_p','repeat_penalty','presence_penalty','frequency_penalty'):
        p.add_argument('--'+key.replace('_','-'),type=float)
    for key in ('top_k','max_tokens','num_predict','repeat_last_n','top_logprobs'):
        p.add_argument('--'+key.replace('_','-'),type=int)
    p.add_argument('--logprobs',action=argparse.BooleanOptionalAction,default=None)
    p.add_argument('--think',action=argparse.BooleanOptionalAction,default=None)
    p.add_argument('--expected-digest')
    p.add_argument('--one-token-diagnostic',action='store_true')
    return p.parse_args(argv)

def validate_options(backend,c):
    opts={k for k in OPTIONS if c.get(k) is not None}
    if backend=='codex' and (opts or c.get('decoder_seed')):raise ValueError('Codex CLI adapter does not expose verified sampling-option/seed control')
    if backend=='api':
        allowed={'temperature','top_p','max_tokens'}
        if opts-allowed:raise ValueError('unsupported sampling option for API')
        supported=set(c.get('supported_options',[]))
        if (opts-{'max_tokens'})-supported or (c.get('decoder_seed') and 'seed' not in supported):raise ValueError('API option/seed requires explicit --supported-options')
    for k in ('presence_penalty','frequency_penalty'):
        if c.get(k) is not None and not -2<=c[k]<=2:raise ValueError('penalty out of range')
    for k in ('temperature','top_p','min_p','repeat_penalty','timeout_s'):
        if c.get(k) is not None and not 0<=c[k]<=100000:raise ValueError('invalid numeric option')
    for k in ('top_p','min_p'):
        if c.get(k) is not None and c[k]>1:raise ValueError('probability option out of range')
    for k in ('top_k','max_tokens','num_predict','repeat_last_n','top_logprobs'):
        if c.get(k) is not None and c[k]<0:raise ValueError('invalid integer option')
    if c.get('max_tokens') is not None and c.get('num_predict') is not None and c['max_tokens']!=c['num_predict']:raise ValueError('conflicting token limits')
    if c.get('timeout_s',85)<=0:raise ValueError('timeout must be positive')
    return c

def config_from(args):
    if not args.model.strip() or any(ord(x)<32 for x in args.model):raise ValueError('invalid model')
    c={k:getattr(args,k) for k in OPTIONS if getattr(args,k,None) is not None}
    for k in ('backend','model','base_url','api_key_env','codex_path','timeout_s','supported_options','max_tokens_field','require_model_match','expected_digest','decoder_seed','one_token_diagnostic'):
        v=getattr(args,k)
        if v is not None:c[k]=v
    if args.codex_path:c['executable']=args.codex_path
    if args.backend=='api' and not args.allow_api and args.execute: raise ValueError('live API requires --allow-api')
    if args.one_token_diagnostic and args.backend!='ollama':raise ValueError('one-token diagnostic is local Ollama only')
    if not args.one_token_diagnostic:c.pop('one_token_diagnostic',None)
    if args.backend=='api':
        c.setdefault('base_url','https://api.openai.com/v1')
        c.setdefault('api_key_env','OPENAI_API_KEY')
        c.setdefault('max_tokens_field','max_completion_tokens')
    else:
        if args.api_key_env or args.max_tokens_field or args.require_model_match is not None or args.supported_options:raise ValueError('API-only options supplied to non-API backend')
        for k in ('api_key_env','max_tokens_field','require_model_match','supported_options'):
            c.pop(k,None)
        if args.backend=='ollama':c.setdefault('base_url','http://127.0.0.1:11434')
        elif args.base_url:raise ValueError('base URL not used for Codex')
    if c.get('base_url'):
        u=urlsplit(c['base_url'])
        if u.username or u.password or u.query or u.fragment or not u.hostname:raise ValueError('base URL must not carry credentials, query or fragment')
        if args.backend=='api' and u.hostname!='api.openai.com' and (not args.api_key_env or args.api_key_env=='OPENAI_API_KEY'):
            raise ValueError('custom API host requires explicit separate credential environment variable')
    if not 0<=args.pause_s<=300:raise ValueError('invalid pause')
    return validate_options(args.backend,c)

def prepare(args):
    c=config_from(args)
    plan=load_plan(args.plan,args.model,args.root_seed,args.replication_id,args.decoder_seed)
    variants=[]
    for t in plan['rows']:
        overrides=t.get('config_overrides',{})
        if overrides and not args.allow_plan_options:raise ValueError('trial options require --allow-plan-options')
        resolved=validate_options(args.backend,{**c,**overrides})
        if args.one_token_diagnostic and (resolved.get('num_predict',resolved.get('max_tokens'))!=1 or resolved.get('think',False) is not False):raise ValueError('one-token diagnostic requires one-token cap and disabled thinking in every trial')
        variants.append(resolved)
    return plan,c,variants

def safe_output(path):
    if path is None:raise ValueError('--execute requires --out')
    p=path.expanduser()
    if p.exists() or p.is_symlink():raise ValueError('output path already exists')
    real=p.resolve()
    # User may write outside the repository. Inside it, raw run output is
    # allowed only in ignored local-runs/; never touch historical files.
    if real.is_relative_to(HERE) and not real.is_relative_to(HERE/'local-runs'):raise ValueError('inside repo use local-runs/new-name')
    return p

def normalize_status(r):
    status=r['status']
    if status!='error':return status
    cause=r.get('error_class') or ''
    if cause in {'authentication','credentials_not_used'}:return 'auth'
    if cause=='rate_limit':return 'quota'
    if cause in {'remote_model_refused','unexpected_response_model','model_digest_mismatch','redirect_refused'}:return 'reroute'
    if cause in {'not_found','model_not_installed','ambiguous_local_model','invalid_config','invalid_endpoint','invalid_model','non_loopback_endpoint','runtime_rejected_request','local_model_unverified'} or cause.startswith('unsupported'):return 'unsupported'
    if cause=='timeout':return 'timeout'
    if cause in {'transport','runtime_unavailable','http_error'}:return 'transport_error'
    if cause in {'truncated','no_answer_thinking_only'}:return 'invalid'
    return 'event_error'

def run(plan,config,variants,args,backend=None):
    if not args.execute:raise ValueError('execution requires --execute')
    if args.backend=='api' and not args.allow_api:raise ValueError('live API requires --allow-api')
    p=safe_output(args.out)
    if backend is None:backend=importlib.import_module('benchcore.'+args.backend)
    # Reserve directory before contacting a service. Probe is explicit execution only.
    p.mkdir(mode=0o700,parents=True,exist_ok=False)
    (p/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2))
    metadata={'backend':args.backend,'model':args.model,'requested_config':{k:v for k,v in config.items() if k not in {'codex_path','executable','base_url'}},
              'attempts':len(plan['rows']),'probe':None}
    def store(): (p/'metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2))
    store()
    try:pr=backend.probe(variants[0])
    except Exception:pr={'status':'error','error_class':'probe_exception','metadata':{}}
    if not isinstance(pr,dict):pr={'status':'error','error_class':'invalid_probe','metadata':{}}
    metadata['probe']=pr
    store()
    stop=pr.get('status')!='ok'
    with (p/'trials.jsonl').open('x') as out:
        for t,c in zip(plan['rows'],variants):
            seed=t.get('seed') if args.decoder_seed else None
            if stop:r={'status':'not_run','raw':None,'metadata':{},'error_class':'prior_blocker'}
            else:
                try:r=backend.generate(t['prompt'],c,seed)
                except Exception:r={'status':'transport_error','raw':None,'metadata':{},'error_class':'adapter_exception'}
                if not isinstance(r,dict) or r.get('status') not in STATUSES:r={'status':'error','raw':None,'metadata':{},'error_class':'invalid_adapter_result'}
            status=normalize_status(r);raw=r.get('raw')
            decoded=parse(t,raw) if status=='ok' else None
            if status=='ok' and decoded is None:status='invalid_format'
            if status in BLOCK:stop=True
            row={'id':t['id'],'arm':t['arm'],'condition':{k:v for k,v in t.items() if k not in {'id','prompt'}},
                 'backend':args.backend,'model':args.model,'status':status,
                 'raw':raw if status=='ok' or (args.one_token_diagnostic and status=='invalid_format' and r['status']=='ok' and isinstance(raw,str) and len(raw)<=256) else None,'decoded':decoded,
                 'error_class':r.get('error_class') if status!='invalid_format' else 'response_format',
                 'metadata':r.get('metadata',{}),'seed':seed}
            print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
            if not stop and args.pause_s:time.sleep(args.pause_s)
    metadata['finished']=True;store()

def main(argv=None):
    args=read_args(argv)
    try:plan,c,variants=prepare(args)
    except (ValueError,OSError) as exc:raise SystemExit(str(exc))
    print(json.dumps({'mode':'execute' if args.execute else 'dry_run','backend':args.backend,'model':args.model,'plan_id':plan['plan_id'],
                      'attempts':len(plan['rows']),'arms':dict(Counter(t['arm'] for t in plan['rows']))},ensure_ascii=False))
    if not args.execute:return
    try:run(plan,c,variants,args)
    except (ValueError,OSError) as exc:raise SystemExit(str(exc))
if __name__=='__main__':main()
