"""Offline summaries plus exact conditional calculations; no model calls."""
import argparse, json, math
from pathlib import Path
from collections import Counter, defaultdict
from itertools import combinations
from functools import lru_cache

from language_comparison import compare_languages, holm
from exact_uniformity import pearson_tail

HERE = Path(__file__).resolve().parent

def load(path):
    with open(path, encoding='utf-8') as src:
        rows=[json.loads(line) for line in src if line.strip()]
    if len({r['id'] for r in rows}) != len(rows):raise ValueError('Duplicate IDs')
    return rows

def summarize(rows):
    groups=defaultdict(list)
    for r in rows: groups[(r['model'],r['lang'])].append(r)
    res={}
    for (m,l), group in sorted(groups.items()):
        valid=[r for r in group if r['status']=='ok']
        c=Counter(r['face'] for r in valid)
        if not set(c)<=set(range(1,7)):raise ValueError('Invalid face')
        n=len(valid)
        tv=sum(abs(c[k]/n-1/6) for k in range(1,7))/2 if n else None
        res[f'{m}/{l}']={'attempts':len(group),'valid':n,'counts':[c[k] for k in range(1,7)],
                        'TVD':tv,'status':dict(Counter(r['status'] for r in group)),
                        'fraction_four_planned_bounds':[c[4]/len(group),(c[4]+len(group)-n)/len(group)]}
    return res

@lru_cache(None)
def exact_pearson(n,q):return pearson_tail(n,q)/6**n

def comparisons(cells):
    uniform=[]
    for key,v in cells.items():
        a=v['counts'];n=sum(a)
        if n:uniform.append(dict(cell=key,chi_square=(6*sum(x*x for x in a)-n*n)/n,p=exact_pearson(n,sum(x*x for x in a))))
    langs=[];pairs=[]
    for model in sorted({k.rsplit('/',1)[0] for k in cells}):
        k,l=f'{model}/it',f'{model}/en'
        if k in cells and l in cells and all(cells[x]['valid'] for x in (k,l)):
            tv,p=compare_languages(cells[k]['counts'],cells[l]['counts']);langs.append(dict(model=model,TVD=tv,p=p))
    for language in ('it','en'):
        for (k,v),(l,w) in combinations(sorted(cells.items()),2):
            if k.endswith('/'+language) and l.endswith('/'+language) and v['valid'] and w['valid']:
                tv,p=compare_languages(v['counts'],w['counts']);pairs.append(dict(group_A=k,group_B=l,TVD=tv,p=p))
    families={'uniformity':uniform,'IT_EN':langs,'model_labels':pairs}
    for group in families.values():
        for row,adjusted in zip(group,holm(r['p'] for r in group)):row['p_Holm']=adjusted
    return families

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,default=HERE/'data')
    parser.add_argument('--conditional-tests',action='store_true',help='Only interpret under IID or exchangeability as appropriate')
    args=parser.parse_args()
    result={}
    for stage in ('baseline','sweep','theory'):
        source=args.data/f'{stage}.jsonl'
        if not source.exists():continue
        rows=load(source)
        if stage=='theory':
            result[stage]={'attempts':len(rows),'six_exact_sixths':sum(r.get('six_sixths',False) for r in rows)}
        else:
            result[stage]=summarize(rows)
    if args.conditional_tests and 'sweep' in result:result['conditional_tests']=comparisons(result['sweep'])
    print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
