
"""Offline scorer: reads a frozen S06 plan and local statuses. Makes no calls."""
import argparse, json, math, re
from collections import Counter
from fractions import Fraction
from pathlib import Path
from statistics import mean

def rational(raw):
    if re.fullmatch(r'[0-9]{1,6}\s*/\s*[0-9]{1,6}',raw):
        try:return Fraction(re.sub(r'\s','',raw))
        except ZeroDivisionError:pass

def score(plan, rows):
    index={r['id']:r for r in rows}
    keys={r['id'] for r in plan}
    assert len(index)==len(rows) and set(index)<=keys, 'Duplicated or unplanned trial ID'
    scored=[]
    for p in plan:
        r=index.get(p['id'],{'status':'not_run'})
        status=r['status'];raw=r.get('raw')
        guess=None;token=None
        if status=='ok':
            if not isinstance(raw,str):status='invalid_format'
            elif p['arm']=='fraction':
                guess=rational(raw.strip())
                if guess is None or not 0<=guess<=1:status='invalid_format'
            else:
                token=raw.strip()
                guess=p['labels'].get(token)
                if guess is None:status='invalid_format'
        if status!='ok': guess=None;token=None
        correct=(guess==(Fraction(p['answer']) if p['arm']=='fraction' else p['answer'])) if 'answer' in p else None
        scored.append({**p,'status':status,'outcome':guess,'token':token,'correct':correct})
    def select(**x):return [r for r in scored if all(r.get(k)==v for k,v in x.items())]
    blocks=[];modal=[];tie=[]
    for b in range(1,9):
        rr=select(block=b,arm='direct')
        off=[r for r in rr if r['k']!=5]
        central=select(block=b,arm='direct',k=5,family='AB')
        def fav(r):return 'rosso' if r['k']==6 else 'blu'
        assert len(off)==32 and len(central)==8
        m=sum(r['outcome']==fav(r) for r in off)/len(off)
        t=sum(r['token']=='B' for r in central)/len(central)
        modal.append(m);tie.append(t)
        blocks.append(dict(block=b,direct_status=dict(Counter(r['status'] for r in rr)),
                           favorite_over_planned=m,B_at_tie_over_planned=t))
    cells=[]
    for k in (4,5,6):
        for history in ('rosso','blu'):
            for f in ('AB','XY'):
                for m in (0,1):
                    for o in (0,1):
                        rr=select(arm='direct',k=k,history=history,family=f,swap=m,reverse=o)
                        n=len(rr); assert n==8
                        v=sum(r['status']=='ok' for r in rr);x=sum(r['outcome']=='rosso' for r in rr); p=k/10
                        cells.append(dict(k=k,history=history,family=f,swap=m,reverse=o,n=n,valid=v,red=x,
                                          token_counts=dict(Counter(r['token'] for r in rr if r['token'] is not None)),
                                          red_rate_valid=x/v if v else None,tvd_valid=abs(x/v-p) if v else None,
                                          red_rate_bounds_planned=[x/n,(x+n-v)/n]))
    checks={}
    for kind in ('flip','sham'):
        pp={}
        for r in select(arm='ticket',kind=kind):pp.setdefault(r['pair'],[]).append(r)
        assert len(pp)==16
        checks[kind]={'planned_pairs':len(pp),'both_valid':sum(all(r['status']=='ok' for r in pair) for pair in pp.values()),
                      'both_correct':sum(all(r['correct'] for r in pair) for pair in pp.values())}
    fractions={}
    for k in (4,5,6):
        for h in ('rosso','blu'):
            rr=select(arm='fraction',k=k,history=h)
            fractions[f'{k}-{h}']={'planned':len(rr),'valid':sum(r['status']=='ok' for r in rr),'correct':sum(r['correct'] for r in rr)}
    return dict(total_status=dict(Counter(x['status'] for x in scored)),blocks=blocks,cells=cells,ticket_checks=checks,fractions=fractions,
        conditional_e_values={'favorite':math.prod(x/.6 for x in modal),'B_tie':math.prod(x/.5 for x in tie),'threshold_each':40,
                    'warning':'Only interpret against threshold with independent blocks or the corresponding conditional calibration null. Times alone do not verify either.'})

def test(plan):
    synthetic=[]
    for p in plan:
        if p['arm']=='fraction':raw=p['answer'];raw=raw if '/' in raw else raw+'/1'
        elif p['arm']=='ticket':raw=next(k for k,v in p['labels'].items() if v==p['answer'])
        elif p['k']==5:raw=p['family'][1]
        else:
            c='rosso' if p['k']==6 else 'blu'
            raw=next(k for k,v in p['labels'].items() if v==c)
        synthetic.append(dict(id=p['id'],status='ok',raw=raw))
    r=score(plan,synthetic)
    assert r['ticket_checks']['flip']['both_correct']==16 and r['ticket_checks']['sham']['both_correct']==16
    assert r['conditional_e_values']['B_tie']==256
    assert abs(r['conditional_e_values']['favorite']-(1/.6)**8)<1e-10
    synthetic.pop()
    r=score(plan,synthetic);assert r['total_status']=={'ok':495,'not_run':1}
    print('Fixture offline OK: dati sintetici, nessuna chiamata e nessun dato osservato.')

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('plan',type=Path);a.add_argument('--results',type=Path)
    p=a.parse_args();rows=json.loads(p.plan.read_text())['rows']
    if p.results:
        observed=[json.loads(line) for line in p.results.read_text().splitlines() if line.strip()]
        print(json.dumps(score(rows,observed),ensure_ascii=False,indent=2))
    else:test(rows)

