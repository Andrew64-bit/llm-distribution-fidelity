"""Reconstructed collector. No requests unless --live is explicit."""
import argparse
import csv
import itertools
import json
import random
import re
import subprocess
import time
from pathlib import Path
from analysis import FIELDS, plan

BLOCK = {"auth", "quota", "rate", "unsupported", "reroute", "tool"}

def schedule(spec):
    runs = list(itertools.chain.from_iterable([cell]*spec["n_attempts_per_cell"] for cell in spec["cells"]))
    random.Random(spec["seed"]).shuffle(runs)
    return runs

def decode(proc, labels, seen):
    """Emit only categorical status, allowed symbol and face; transient IDs kept in memory."""
    diag = (proc.stdout + " " + proc.stderr).lower()
    signals = {
        "quota": r"usage limit|insufficient_quota|out of credits|exceeded your quota|limit reached",
        "rate": r"too many requests|rate limit|http 429",
        "auth": r"unauthorized|authentication failed",
        "unsupported": r"unsupported model|model does not exist|not available for|not supported",
        "reroute": r"model has been changed|switched to model|falling back to model|routed to a different model",
    }
    for status, pattern in signals.items():
        if re.search(pattern, diag):
            return status, "", ""
    try:
        events = [json.loads(s) for s in proc.stdout.splitlines() if s.strip()]
        threads = [e["thread_id"] for e in events if e["type"] == "thread.started"]
        items = [e["item"] for e in events if e["type"] == "item.completed"]
        turns = [e for e in events if e["type"] == "turn.completed"]
        if proc.returncode or len(turns) != 1 or len(threads) != 1:
            return "error", "", ""
        if threads[0] in seen:
            return "duplicate", "", ""
        seen.add(threads[0])
        others = {x["type"] for x in items if x["type"] not in ("agent_message", "reasoning")}
        if any(e["type"] in ("error", "turn.failed") for e in events) or others == {"error"}:
            return "event_error", "", ""
        if others:
            return "tool", "", ""
        answers = [x["text"].strip() for x in items if x["type"] == "agent_message"]
    except (ValueError, KeyError, TypeError, AttributeError):
        return "error", "", ""
    if len(answers) != 1 or answers[0] not in labels:
        return "invalid", "", ""
    return "ok", answers[0], labels[answers[0]]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preview", action="store_true")
    mode.add_argument("--live", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--codex", type=Path)
    opt = parser.parse_args()
    spec = plan()
    runs = schedule(spec)
    if opt.preview:
        print(f"Preview: {len(runs)} planned attempts; no CLI invoked.")
        print(json.dumps(runs))
        return
    if not opt.output or not opt.codex or not opt.codex.is_absolute() or not opt.codex.is_file():
        parser.error("--live requires --output (new directory) and a valid absolute --codex path")
    directory = opt.output.resolve()
    directory.mkdir(exist_ok=False)
    cwd = directory / "empty"; cwd.mkdir()
    flags = [spec["model"] if f == "MODEL" else f for f in spec["flags"]]
    try:
        v = subprocess.run([str(opt.codex), "--version"], capture_output=True, text=True, timeout=15, check=True)
        version = v.stdout.strip()
        if not re.fullmatch(r"codex-cli [0-9A-Za-z.+-]+", version):
            version = None
    except (OSError, subprocess.SubprocessError):
        version = None
    (directory / "plan.json").write_text(json.dumps({**spec, "observed_cli_version": version, "schedule": runs}, ensure_ascii=False, indent=2))
    stop = None
    seen = set(); technical_errors = 0
    with (directory / "observations.csv").open("x", newline="") as f:
        writer = csv.writer(f); writer.writerow(FIELDS)
        for i, cell in enumerate(runs, 1):
            cfg = spec["cells"][cell]
            command = [str(opt.codex), *flags, "-C", str(cwd), cfg["prompt"]]
            try:
                proc = subprocess.run(command, cwd=cwd, stdin=subprocess.DEVNULL,
                                      capture_output=True, text=True, timeout=85)
                status, symbol, face = decode(proc, cfg["labels"], seen)
            except subprocess.TimeoutExpired:
                status, symbol, face = "timeout", "", ""
            except OSError:
                status, symbol, face = "error", "", ""
            writer.writerow((i, cell, status, symbol, face)); f.flush()
            technical_errors += status in ("error", "timeout", "event_error")
            if status in BLOCK or technical_errors >= 5:
                stop = status if status in BLOCK else "repeated_transport_errors"
                break
            if i < len(runs):
                time.sleep(1.08)
    (directory / "run-status.json").write_text(json.dumps({"completed_attempts":i,"stop_reason":stop}))
    print(f"Recorded {i}/{len(runs)} attempts; stop reason: {stop or 'none'}")

if __name__ == "__main__":
    main()

