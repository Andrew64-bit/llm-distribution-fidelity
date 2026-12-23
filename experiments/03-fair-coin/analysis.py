"""Offline coin analysis. Run from any working directory."""
import argparse
import csv
import json
from collections import Counter
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = ("attempt", "cell", "status", "symbol", "face")
STATUSES = ("ok", "invalid", "error", "timeout", "duplicate", "event_error", "tool", "auth", "quota", "rate", "unsupported", "reroute")

def plan():
    return json.loads((HERE / "plan.json").read_text())

def summarize(rows, spec):
    rows = list(rows)
    ids = set()
    for row in rows:
        number = int(row["attempt"])
        cell = row["cell"]
        if number <= 0 or number in ids or cell not in spec["cells"] or row["status"] not in STATUSES:
            raise ValueError(f"Bad row: {number}")
        ids.add(number)
        if row["status"] == "ok" and spec["cells"][cell]["labels"].get(row["symbol"]) != row["face"]:
            raise ValueError(f"Symbol-face mismatch: {number}")
        if row["status"] == "ok" and row["face"] not in ("testa", "croce"):
            raise ValueError(f"Bad valid face: {number}")
        if row["status"] != "ok" and (row["symbol"] or row["face"]):
            raise ValueError(f"Unexpected excluded outcome: {number}")
    cells = {}
    labeled = Counter()
    for name, cfg in spec["cells"].items():
        group = [r for r in rows if r["cell"] == name]
        valid = [r for r in group if r["status"] == "ok"]
        n = len(valid); h = sum(r["face"] == "testa" for r in valid)
        symbols = Counter(r["symbol"] for r in valid)
        if cfg.get("order"):
            labeled.update(r["face"] for r in valid)
        p = min(1.0, sum(comb(n,k) for k in range(min(h,n-h)+1)) / 2**(n-1)) if n else None
        cells[name] = dict(attempts=len(group), valid=n, heads=h, tails=n-h,
                           symbols=dict(symbols), heads_rate=h/n if n else None,
                           tvd=abs(h/n-.5) if n else None, p_iid_two_sided=p)
        if cfg.get("order"):
            cells[name]["first_displayed"] = symbols[cfg["order"][0]]
    if all(c["valid"] == spec["n_attempts_per_cell"] == c["attempts"] for c in cells.values()):
        q = 0.0
        for i, c in enumerate(sorted(cells.values(), key=lambda c: c["p_iid_two_sided"])):
            q = max(q, min(1.0, (len(cells)-i)*c["p_iid_two_sided"]))
            c["p_iid_holm"] = q
    return dict(attempts=len(rows), statuses=dict(Counter(r["status"] for r in rows)),
                cells=cells, labeled_faces_aggregate=dict(labeled))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=HERE / "data/observations.csv")
    args = parser.parse_args()
    with args.data.open(newline="") as file:
        reader = csv.DictReader(file)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("Unexpected CSV schema")
        print(json.dumps(summarize(reader, plan()), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()

