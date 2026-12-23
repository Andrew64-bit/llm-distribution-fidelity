"""Legacy plan adapters: replication, never historical log rewriting."""
import hashlib
import json
import random
from pathlib import Path
from .contracts import validate_trial

def _answer(row):
    if row.get('arm') in {'fraction','probability'} or row.get('mode')=='probability':return 'fraction'
    labels=row.get('labels',{})
    if not labels:return 'die'
    return 'symbol' if all(len(x)==1 for x in labels) else 'word'

def _arm(row):
    mode=row.get('mode')
    return row.get('arm') or {'probability':'fraction','controllo':'ticket','sampling':'direct','diretto':'direct'}.get(mode,'direct')

def load_plan(path,model,root_seed=221206,replication_id=None,decoder_seed=False):
    path=Path(path);raw=path.read_bytes();data=json.loads(raw)
    if not isinstance(data,dict):raise ValueError('plan must be object')
    rows=[]
    source_id=data.get('plan_id',data.get('experiment_id',path.parent.name+'-'+path.stem))
    if 'rows' in data:
        rows=[dict(r) for r in data['rows']]
        frozen=any(str(r.get('id','')).startswith('S06-B') for r in rows) and len(rows)==496
        if frozen and not replication_id:raise ValueError('Frozen S06 plan: use its existing dedicated collector; explicit --replication-id needed for a separate experiment')
        if frozen and str(replication_id).startswith('S06'):raise ValueError('replication_id must not start S06')
    elif 'tasks_by_launch_id' in data:
        for i,x in enumerate(data['tasks_by_launch_id'],1):
            t=dict(x);t['id']=f'S05R-{i:04d}';t['prompt']=data['prompts'][x['key']]
            rows.append(t)
    elif 'cells' in data:
        for key,x in data['cells'].items():
            for _ in range(x.get('n',data.get('n_attempts_per_cell',0))):
                rows.append({**x,'cell':key})
        random.Random(root_seed).shuffle(rows)
    elif 'models' in data and 'prompts' in data:
        # A new chosen backend/model is compared separately. Do not equate it
        # with all historical CLI identifiers or multiply calls silently.
        for lang,prompt in data['prompts'].items():
            rows.extend({'lang':lang,'prompt':prompt,'answer_kind':'die','arm':'direct'} for _ in range(data['n']))
        random.Random(root_seed).shuffle(rows)
    elif 'prompt' in data:
        rows=[{'prompt':data['prompt'],'arm':'direct','answer_kind':'die','lang':'it'} for _ in range(data.get('checks',[120])[0])]
    elif set(data)=={'it','en'} and all(isinstance(v,str) for v in data.values()):
        rows=[{'lang':l,'prompt':p,'arm':'theory','answer_kind':'six_fractions'} for l,p in data.items()]
    else:raise ValueError('unknown legacy plan schema')
    if not rows:raise ValueError('zero trials')
    used=set();seen_seed=set();byid={};normalized=[]
    for i,r in enumerate(rows,1):
        r.setdefault('id',f'T{i:06d}')
        if not r.get('labels') and set(r.get('order',[]))=={'testa','croce'}:r['labels']={'testa':'testa','croce':'croce'}
        if replication_id:
            if r.get('replay_of'):raise ValueError('seed replay and rewritten replication IDs must be planned separately')
            r['source_trial_id']=r['id'];r['id']=f'{replication_id}.{i:06d}'
        r.setdefault('arm',_arm(r));r.setdefault('answer_kind',_answer(r))
        if 'p' in r and r.get('arm')=='direct' and isinstance(r['p'],int) and r['p']>1:r.setdefault('reference_red',r['p']/10)
        validate_trial(r)
        if r['id'] in used:raise ValueError('duplicate trial ID')
        used.add(r['id'])
        if decoder_seed:
            if r.get('replay_of'):
                if r.get('arm')!='seed_replay' or r['replay_of'] not in byid:raise ValueError('seed replay must name earlier trial')
                previous=byid[r['replay_of']]
                if r.get('prompt')!=previous.get('prompt') or r.get('config_overrides',{})!=previous.get('config_overrides',{}):raise ValueError('seed replay condition differs')
                if 'seed' in r and r['seed']!=previous['seed']:raise ValueError('seed replay mismatch')
                r['seed']=previous['seed']
            else:
                if 'seed' not in r:
                    seed=int.from_bytes(hashlib.sha256(f'{root_seed}:{source_id}:{r["id"]}'.encode()).digest()[:8],'big')%(2**31)
                    while seed in seen_seed:seed=(seed+1)%(2**31)
                    r['seed']=seed
                if r['seed'] in seen_seed:raise ValueError('duplicate trial seed outside declared replay')
            seen_seed.add(r['seed'])
        elif 'seed' in r:raise ValueError('plan declares decoder seeds; explicit --decoder-seed required')
        byid[r['id']]=r;normalized.append(r)
    return {'plan_id':replication_id or source_id,'source_plan_sha256':hashlib.sha256(raw).hexdigest(),
            'replication':bool(replication_id),'requested_model':model,'root_seed':root_seed,'decoder_seed_requested':decoder_seed,
            'attempts':len(normalized),'rows':normalized}
