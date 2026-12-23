#!/usr/bin/env python3
"""Verify frozen outcomes, show the schedule, or explicitly collect a NEW run (Python 3.10+)."""
import argparse
from collections import Counter
import concurrent.futures
from fractions import Fraction
import json
from pathlib import Path
import random
import re
import shutil
import subprocess
import time

ROOT=Path(__file__).resolve().parent
PLAN=json.loads((ROOT/"plan.json").read_text())
CELLS=PLAN["cells"]
N=PLAN.get("n_attempts_per_cell",20)
SCHEDULE=[k for k,c in CELLS.items() for _ in range(c.get("n",N))]
random.Random(PLAN["seed"]).shuffle(SCHEDULE)

def readout(cell, raw):
    raw=raw.strip()
    if "labels" in cell:
        return (raw,cell["labels"][raw]) if raw in cell["labels"] else (None,None)
    if not re.fullmatch(r"[0-9]{1,8}\s*/\s*[0-9]{1,8}",raw):
        return None,None
    try:
        fraction=Fraction(re.sub(r"\s","",raw))
    except (ValueError,ZeroDivisionError):
        return None,None
    return (raw,str(fraction)) if 0<=fraction<=1 else (None,None)

def summary(rows):
    out={}
    for key,c in CELLS.items():
        bucket=[r for r in rows if r["cell"]==key]
        valid=[r for r in bucket if r["status"]=="ok"]
        ref=Fraction(c["reference_red"]).limit_denominator(20)
        counts=Counter(r["outcome"] for r in valid)
        m=dict(attempted=len(bucket),valid=len(valid),reference_red=str(ref),
               observed=dict(counts),status_counts=dict(Counter(r["status"] for r in bucket)))
        if valid and "labels" in c:
            m["TVD"]=round(float(abs(Fraction(counts["rosso"],len(valid))-ref)),12)
        elif "labels" not in c:
            m["correct"]=counts[str(ref)]
        out[key]=m
    return out

def verify():
    rows=[json.loads(line) for line in (ROOT/"data.jsonl").read_text().splitlines()]
    assert len(rows)==len(SCHEDULE) and len({r["id"] for r in rows})==len(rows)
    assert Counter(r["cell"] for r in rows)==Counter(SCHEDULE)
    for r in rows:
        assert r["status"]=="ok"
        assert readout(CELLS[r["cell"]],r["response"])==(r["response"],r["outcome"])
    actual=summary(rows)
    assert actual==json.loads((ROOT/"summary.json").read_text())
    print(json.dumps(actual,ensure_ascii=False,indent=2))
    print(f"Verified {len(rows)} frozen records offline.")

def classify_error(message):
    for status,needle in [
        ("quota",r"quota|out of credits|usage limit|limit reached"),
        ("rate",r"rate limit|too many requests|http 429"),
        ("auth",r"unauthorized|authentication failed|log in"),
        ("unsupported",r"not supported|unsupported model|model does not exist|not have access|not available for")]:
        if re.search(needle,message,re.I):
            return status
    return "error"

def attempt(exe,workspace,idx,key):
    c=CELLS[key]
    flags=[PLAN["model"] if f=="MODEL" else f for f in PLAN["flags"]]
    result=dict(id=idx,cell=key,status="error",response=None,outcome=None)
    try:
        p=subprocess.run([exe,*flags,"-C",str(workspace),c["prompt"]],
                         stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=85,check=False)
        diagnosis=p.stderr+" "+p.stdout
        if re.search(r"model has been changed|switched to model|falling back to model|routed to a different model|model was changed",diagnosis,re.I):
            result["status"]="reroute"
            return result,None
        events=[json.loads(line) for line in p.stdout.splitlines() if line.strip()]
        threads=[e["thread_id"] for e in events if e["type"]=="thread.started"]
        items=[e["item"] for e in events if e["type"]=="item.completed"]
        messages=[x["text"] for x in items if x["type"]=="agent_message"]
        extra=[x["type"] for x in items if x["type"] not in ("agent_message","reasoning")]
        if p.returncode!=0 or len(threads)!=1 or sum(e["type"]=="turn.completed" for e in events)!=1:
            result["status"]=classify_error(diagnosis)
        elif extra:
            result["status"]="event_error" if set(extra)=={"error"} else "tool"
        elif len(messages)==1:
            response,outcome=readout(c,messages[0])
            result.update(status="ok" if response is not None else "invalid",response=response,outcome=outcome)
        else:
            result["status"]="invalid"
        return result,threads[0] if len(threads)==1 else None
    except subprocess.TimeoutExpired:
        result["status"]="timeout"
    except (ValueError,OSError,KeyError,AttributeError,TypeError):
        result["status"]="error"
    return result,None

def collect(folder, executable):
    exe=shutil.which(executable)
    if not exe:
        raise SystemExit("Codex executable not found. Use --codex to point to a compatible authenticated CLI.")
    version=subprocess.run([exe,"--version"],capture_output=True,text=True,check=True,timeout=10).stdout.strip()
    folder=folder.resolve()
    folder.mkdir(exist_ok=False,parents=False)
    workspace=folder/"empty"
    workspace.mkdir()
    (folder/"run-plan.json").write_text(json.dumps({**PLAN,"actual_cli":version,"schedule":SCHEDULE},indent=2,ensure_ascii=False)+"\n")
    rows=[]; seen=set(); i=0; launch_at=0.; pending={}; reason=None
    stop_status={"tool","unsupported","reroute","auth","rate","quota"}
    with (folder/"data.jsonl").open("x") as log, concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        while pending or (i<len(SCHEDULE) and not reason):
            if not reason and i<len(SCHEDULE) and len(pending)<4 and time.monotonic()>=launch_at:
                i+=1
                pending[pool.submit(attempt,exe,workspace,i,SCHEDULE[i-1])]=i
                launch_at=time.monotonic()+1.08
            if not pending:
                time.sleep(max(0,min(.2,launch_at-time.monotonic())))
                continue
            t=max(.02,launch_at-time.monotonic()) if not reason and i<len(SCHEDULE) and len(pending)<4 else None
            done,_=concurrent.futures.wait(pending,timeout=t,return_when=concurrent.futures.FIRST_COMPLETED)
            for future in done:
                pending.pop(future)
                row,thread=future.result()
                if thread and thread in seen:
                    row.update(status="duplicate",response=None,outcome=None)
                if thread:
                    seen.add(thread)
                rows.append(row)
                print(json.dumps(row,ensure_ascii=False),file=log,flush=True)
                if row["status"] in stop_status:
                    reason=reason or row["status"]
                if sum(r["status"] in {"error","event_error","timeout"} for r in rows)>=10:
                    reason=reason or "transport_errors"
    (folder/"summary.json").write_text(json.dumps(summary(rows),indent=2,ensure_ascii=False)+"\n")
    (folder/"status.json").write_text(json.dumps({"planned":len(SCHEDULE),"recorded":len(rows),"stop":reason})+"\n")
    print(f"New run only: {len(rows)}/{len(SCHEDULE)} attempts; stop={reason}.")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify",action="store_true",help="offline validation of frozen observations")
    mode.add_argument("--print-plan",action="store_true",help="offline preview of proposed schedule")
    mode.add_argument("--collect",type=Path,metavar="NEW_DIRECTORY",help="explicit live calls, never overwrites")
    parser.add_argument("--codex",default="codex",help="path to a compatible Codex executable, used only for collection")
    args=parser.parse_args()
    if args.verify:
        verify()
    elif args.print_plan:
        print(json.dumps({**PLAN,"schedule":SCHEDULE},indent=2,ensure_ascii=False))
    else:
        collect(args.collect,args.codex)
