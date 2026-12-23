
"""Create a fresh schedule for a new S06 replication; no model inference."""
import argparse, datetime as dt, json, os, runpy, subprocess
from pathlib import Path
from zoneinfo import ZoneInfo
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--run-dir',required=True,type=Path)
    a.add_argument('--first-date',required=True,type=dt.date.fromisoformat)
    a.add_argument('--timezone',default='Europe/Rome')
    a.add_argument('--cli',default='codex')
    args=a.parse_args()
    base=Path(__file__).resolve().parent
    if os.environ.get('PYTHONOPTIMIZE') or not __debug__:a.error('Do not disable assertions.')
    code=runpy.run_path(str(base/'collect.py'),run_name='s06')
    z=ZoneInfo(args.timezone); ws=[]
    for i in range(8):
        d=args.first_date+dt.timedelta(days=i//2)
        start=dt.datetime.combine(d,dt.time(8 if i%2==0 else 18),z)
        ws.append({'block':i+1,'start':start.isoformat(),'latest_start':(start+dt.timedelta(hours=2)).isoformat()})
    if dt.datetime.now(dt.timezone.utc)>=dt.datetime.fromisoformat(ws[0]['start']):a.error('Choose a first date whose morning slot is in the future.')
    version=subprocess.check_output([args.cli,'--version'],text=True,timeout=20).strip()
    cfg={'windows':ws,'plan_sha256':code['digest'](base/'plan.json'),'collector_sha256':code['digest'](base/'collect.py'),
         'model':code['MODEL'],'flags':code['FLAGS'],'cli_version':version,'frozen_before_first_block':True}
    args.run_dir.mkdir(parents=True,exist_ok=False)
    (args.run_dir/'schedule.json').write_text(json.dumps(cfg,indent=2))
    print(json.dumps(cfg,indent=2))
if __name__=='__main__':main()

