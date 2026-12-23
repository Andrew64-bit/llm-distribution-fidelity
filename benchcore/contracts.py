"""Plan format validation and strict, backend-independent parsing."""
import re
from fractions import Fraction

KINDS={'die','symbol','word','fraction','six_fractions'}
OPTIONS={'temperature','top_p','top_k','min_p','repeat_penalty','repeat_last_n','presence_penalty','frequency_penalty','max_tokens','num_predict','logprobs','top_logprobs','think'}
BLOCK={'auth','quota','unsupported','reroute'}
STATUSES={'ok','timeout','transport_error','auth','quota','unsupported','reroute','invalid','event_error','parse_error','error'}

def parse(trial,raw):
    """Return canonical result; None is invalid. No relaxed regex extraction."""
    if not isinstance(raw,str):return None
    r=raw.strip()
    kind=trial['answer_kind']
    if kind=='die':return int(r) if re.fullmatch('[1-6]',r) else None
    if kind in {'symbol','word'}:return trial.get('labels',{}).get(r)
    if kind=='fraction':
        if not re.fullmatch(r'[0-9]{1,6}\s*/\s*[0-9]{1,6}',r):return None
        try:
            q=Fraction(re.sub(r'\s','',r))
            return str(q) if 0<=q<=1 else None
        except ZeroDivisionError:return None
    if kind=='six_fractions':
        vals=re.split(r'[\s,;]+',re.sub(r'\s*/\s*','/',r))
        if len(vals)!=6:return None
        try:
            qs=[Fraction(x) for x in vals if re.fullmatch(r'[0-9]{1,6}/[0-9]{1,6}',x)]
            return [str(x) for x in qs] if len(qs)==6 and all(0<=q<=1 for q in qs) else None
        except (ValueError,ZeroDivisionError):return None
    raise ValueError('unsupported answer kind')

def validate_trial(t):
    if not isinstance(t.get('id'),str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}',t['id']):raise ValueError('invalid trial ID')
    if not isinstance(t.get('prompt'),str) or not t['prompt'].strip():raise ValueError('empty prompt')
    if t.get('answer_kind') not in KINDS:raise ValueError('unsupported answer kind')
    if t['answer_kind'] in {'symbol','word'} and (not isinstance(t.get('labels'),dict) or not t['labels']):raise ValueError('missing labels')
    opts=t.get('config_overrides',{})
    if not isinstance(opts,dict) or set(opts)-OPTIONS:raise ValueError('unsupported row config override')
    if 'seed' in t and (type(t['seed']) is not int or not 0<=t['seed']<2**31):raise ValueError('invalid explicit seed')
    return t
