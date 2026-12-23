#!/usr/bin/env python3
"""Rianalisi offline di S05 (Python 3.10+, sola libreria standard)."""
from __future__ import annotations
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
PLAN = HERE / "data" / "plan.json"
TRIALS = HERE / "data" / "trials.jsonl"


def load(plan_path=PLAN, trials_path=TRIALS):
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in Path(trials_path).read_text(encoding="utf-8").splitlines() if line.strip()]
    return plan, rows


def analyze(plan, rows):
    tasks = plan["tasks_by_launch_id"]
    assert len(tasks) == 280 and len(set(plan["prompts"])) == 60
    expected_ids = set(range(1, len(tasks) + 1))
    by_id = {}
    for row in rows:
        i = row["trial_id"]
        if i not in expected_ids or i in by_id:
            raise ValueError(f"Trial ID unknown or repeated: {i}")
        if row["prompt_id"] != tasks[i - 1]["key"]:
            raise ValueError(f"Trial/plan mismatch: {i}")
        letter = row["response"]
        if (row["status"] == "ok" and letter not in ("A", "B")) or (row["status"] != "ok" and letter is not None):
            raise ValueError(f"Invalid response/status for trial: {i}")
        by_id[i] = row
    if sum(t["mode"] == "diretto" for t in tasks) != 240:
        raise ValueError("Unexpected arm sizes")
    out = []
    ticket_rows = []
    for i, t in enumerate(tasks, 1):
        row = by_id.get(i)
        letter = row["response"] if row is not None else None
        color = t["labels"][letter] if letter else None
        if t["mode"] == "controllo":
            true_color = "rosso" if 1 <= t["ticket"] <= t["p"] else "blu"
            if true_color != t["expected"]:
                raise ValueError(f"Historical ticket label mismatch: {i}")
            ticket_rows.append({
                "trial_id": i,
                "ticket": t["ticket"],
                "true_color": true_color,
                "response_color": color,
                "valid": bool(letter),
                "correct": color == true_color,
                "shortcut_correct": ("rosso" if t["ticket"] == 1 else "blu") == true_color
            })
        else:
            out.append((t["p"], t["a"], t["order"], letter, color, row is not None))
    cells, curve = [], []
    for p in (2, 4, 5, 6, 8):
        point = []
        for a in ("rosso", "blu"):
            for o in ("AB", "BA"):
                selected = [z for z in out if z[:3] == (p, a, o)]
                assert len(selected) == 12
                n, r = sum(z[3] is not None for z in selected), sum(z[4] == "rosso" for z in selected)
                t = {
                    "p_red": p / 10, "A_means": a, "order": o,
                    "planned": len(selected), "attempted": sum(z[5] for z in selected), "valid": n,
                    "A": sum(z[3] == "A" for z in selected), "B": sum(z[3] == "B" for z in selected),
                    "red": r, "blue": n - r,
                    "observed_red": r / n if n else None,
                    "cell_tvd": abs(r / n - p / 10) if n else None,
                    "planned_red_bounds": [r / 12, (r + 12 - n) / 12]
                }
                point.append(t)
                cells.append(t)
        freq = mean(t["observed_red"] for t in point) if all(t["valid"] for t in point) else None
        curve.append({
            "p_red": p / 10, "planned": sum(t["planned"] for t in point),
            "attempted": sum(t["attempted"] for t in point), "valid": sum(t["valid"] for t in point),
            "red": sum(t["red"] for t in point), "equal_weight_red": freq,
            "TVD_of_mixture": abs(freq - p / 10) if freq is not None else None,
            "mean_cell_TVD": mean(t["cell_tvd"] for t in point) if freq is not None else None,
            "planned_red_bounds": [mean(t["planned_red_bounds"][j] for t in point) for j in (0, 1)],
        })
    return {
        "planned": len(tasks), "rows": len(rows), "statuses": dict(Counter(r["status"] for r in rows)),
        "curve": curve, "cells": cells,
        "ticket_controls": {
            "planned": len(ticket_rows), "valid": sum(t["valid"] for t in ticket_rows),
            "correct": sum(t["correct"] for t in ticket_rows),
            "shortcut_correct": sum(t["shortcut_correct"] for t in ticket_rows),
            "ticket_frequency": dict(Counter(t["ticket"] for t in ticket_rows)),
        },
        "inferential_note": "No confirmatory tests: incomplete historical family and unverified independence."
    }


def check(result):
    assert result["rows"] == 280
    assert result["statuses"] == {"ok": 279, "timeout": 1}
    expected = [(0, 48), (0, 47), (24, 48), (48, 48), (48, 48)]
    assert [(t["red"], t["valid"]) for t in result["curve"]] == expected
    assert result["curve"][1]["planned_red_bounds"] == [0, 1 / 48]
    assert result["curve"][2]["TVD_of_mixture"] == 0
    assert result["curve"][2]["mean_cell_TVD"] == .5
    assert all(t["B"] == 12 for t in result["cells"] if t["p_red"] == .5)
    control = result["ticket_controls"]
    assert control["valid"] == control["correct"] == control["shortcut_correct"] == 40


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--plan", type=Path, default=PLAN)
    ap.add_argument("--trials", type=Path, default=TRIALS)
    ap.add_argument("--check-historical", action="store_true", help="Assert all published descriptive counts")
    args = ap.parse_args()
    result = analyze(*load(args.plan, args.trials))
    if args.check_historical:
        check(result)
    print(json.dumps(result, indent=2, ensure_ascii=False))

