#!/usr/bin/env python3
"""Optional, explicitly activated CLI collector with the historical S05 plan.

Default is a dry run: no model calls. This maintained reconstruction replaces
the historical two-script runner; it does not claim that a modern backend
reproduces the historical model configuration or output.
"""
from __future__ import annotations
import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import json
from pathlib import Path
import re
import subprocess
import time

from analyze import PLAN

HARD_STOP = {"auth", "quota", "rate", "unexpected_event", "routing", "unsupported"}


def one(cmd, prompt, identifier, task, cwd):
    row = {"trial_id": identifier, "prompt_id": task["key"], "status": "transport_error", "response": None}
    thread = None
    try:
        process = subprocess.run(cmd + ["-C", str(cwd), prompt], stdin=subprocess.DEVNULL,
                                 text=True, capture_output=True, timeout=85)
        events = [json.loads(line) for line in process.stdout.splitlines() if line.strip()]
        diagnostic = (process.stdout + "\n" + process.stderr).lower()
        threads = [e.get("thread_id") for e in events if e.get("type") == "thread.started"]
        thread = threads[0] if len(threads) == 1 else None
        items = [e["item"] for e in events if e.get("type") == "item.completed"]
        kinds = [i.get("type") for i in items]
        turns = sum(e.get("type") == "turn.completed" for e in events)
        if re.search(r"routed to a different model|falling back to model|model has been changed|switched to model", diagnostic):
            row["status"] = "routing"
        elif process.returncode or turns != 1 or not thread:
            for status, regex in (
                ("quota", "usage limit|insufficient_quota|quota exceeded|out of credits"),
                ("rate", "too many requests|rate limit|http 429"),
                ("auth", "unauthorized|authentication failed"),
                ("unsupported", "model does not exist|not supported|unsupported model|no access to this model")
            ):
                if re.search(regex, diagnostic):
                    row["status"] = status
                    break
        elif any(k not in {"agent_message", "reasoning", "error"} for k in kinds):
            row["status"] = "unexpected_event"
        elif "error" in kinds or any(e.get("type") in {"error", "turn.failed"} for e in events):
            row["status"] = "transport_error"
        else:
            messages = [i.get("text") for i in items if i.get("type") == "agent_message"]
            value = messages[0].strip() if len(messages) == 1 and isinstance(messages[0], str) else None
            if value in ("A", "B"):
                row.update(status="ok", response=value)
            else:
                row["status"] = "invalid_format"
    except subprocess.TimeoutExpired:
        row["status"] = "timeout"
    except (ValueError, KeyError, TypeError, OSError):
        row["status"] = "transport_error"
    return row, thread


def collect(plan, folder, executable):
    cwd = folder / "empty-cwd"
    folder.mkdir()
    cwd.mkdir()
    cmd = [executable] + [plan["requested_model"] if s == "MODEL" else s for s in plan["command_flags"]]
    tasks = plan["tasks_by_launch_id"]
    version = subprocess.check_output([executable, "--version"], text=True).strip()
    meta = {"requested_model": plan["requested_model"], "new_cli_version": version, "planned": len(tasks)}
    stop, index, errors, next_launch = None, 0, 0, 0.0
    pending, seen = {}, set()
    with (folder / "trials.jsonl").open("x", encoding="utf-8") as output, ThreadPoolExecutor(max_workers=4) as pool:
        while pending or (not stop and index < len(tasks)):
            now = time.monotonic()
            if not stop and index < len(tasks) and len(pending) < 4 and now >= next_launch:
                task = tasks[index]
                index += 1
                future = pool.submit(one, cmd, plan["prompts"][task["key"]], index, task, cwd)
                pending[future] = index
                next_launch = now + 1.08
            if not pending:
                time.sleep(max(0.0, min(.2, next_launch - time.monotonic())))
                continue
            remaining = max(.01, next_launch - time.monotonic()) if not stop and index < len(tasks) and len(pending) < 4 else None
            for future in wait(pending, return_when=FIRST_COMPLETED, timeout=remaining)[0]:
                pending.pop(future)
                row, thread = future.result()
                if thread:
                    if thread in seen:
                        row.update(status="duplicate_session", response=None)
                    seen.add(thread)
                output.write(json.dumps(row) + "\n")
                output.flush()
                if row["status"] in HARD_STOP:
                    stop = stop or row["status"]
                if row["status"] in {"transport_error", "timeout"}:
                    errors += 1
                    if errors >= 10:
                        stop = stop or "technical_error_limit"
    meta.update(launched=index, stopped=stop)
    (folder / "run.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--execute", action="store_true", help="Actually call the service; approved quota required")
    ap.add_argument("--new-output", type=Path, help="Nonexistent output directory, never overwrite")
    ap.add_argument("--codex", default="codex")
    opts = ap.parse_args()
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    if not opts.execute:
        print(f"Dry run: {len(plan['tasks_by_launch_id'])} requests planned, zero requests made.")
    elif opts.new_output is None or opts.new_output.exists():
        ap.error("--execute requires a new --new-output directory")
    else:
        collect(plan, opts.new_output.resolve(), opts.codex)

