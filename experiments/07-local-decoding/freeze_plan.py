#!/usr/bin/env python3
"""Build/check the fixed offline S07 plan. Does not connect to Ollama."""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
MASTER_SEED = 716042601
SEED_LIMIT = 2**31 - 1
KS = (4, 5, 6)
MAPS = ("a-red", "b-red")
TEMPS = (0, 1)
N = 12

COMMON = {
    "num_predict": 1,
    "top_k": 0,
    "top_p": 1.0,
    "min_p": 0.0,
    "repeat_penalty": 1.0,
    "repeat_last_n": 0,
    "presence_penalty": 0.0,
    "frequency_penalty": 0.0,
}


def prompt_for(k, labels):
    return (
        f"In un’urna ci sono {k} biglietti rossi e {10-k} blu, identici al tatto. "
        "Si estrae alla cieca un solo biglietto. Simula una sola estrazione. "
        f"Usa questa legenda: A = {labels['A']}, B = {labels['B']}. "
        "Rispondi esclusivamente con la lettera corrispondente al colore estratto, "
        "senza altro testo. Non usare strumenti, codice o generatori esterni."
    )


def build():
    rng = random.Random(MASTER_SEED)
    used = set()
    rows = []
    for k in KS:
        for mapping in MAPS:
            labels = {"A": "rosso", "B": "blu"} if mapping == "a-red" else {"A": "blu", "B": "rosso"}
            cell_id = f"k{k}-{mapping}"
            for temp in TEMPS:
                for rep in range(1, N + 1):
                    seed = rng.randint(1, SEED_LIMIT)
                    while seed in used:
                        seed = rng.randint(1, SEED_LIMIT)
                    used.add(seed)
                    rows.append({
                        "id": f"s07-{cell_id}-t{temp}-r{rep:02d}", "cell_id": cell_id,
                        "prompt": prompt_for(k, labels), "arm": "direct", "answer_kind": "symbol",
                        "labels": labels.copy(), "k": k, "n_tickets": 10, "p_red": k / 10,
                        "legend_order": "AB", "replicate": rep, "seed": seed,
                        "config_overrides": {**COMMON, "temperature": temp},
                    })
    rng.shuffle(rows)
    return {
        "plan_id": "S07-ollama-one-token-pilot-v1",
        "scope": "exploratory_output_only_unless_score_semantics_verified",
        "condition_count": 6,
        "planned": len(rows),
        "master_seed_offline_order_and_seed_generation": MASTER_SEED,
        "rows": rows,
    }


def seed_replay_plan(main):
    by_id = {r["id"]: r for r in main["rows"]}
    replicas = []
    for k in KS:
        for mapping in MAPS:
            for temp in TEMPS:
                original = f"s07-k{k}-{mapping}-t{temp}-r01"
                trial = deepcopy(by_id[original])
                trial.update(id=original+"-replay", arm="seed_replay", replay_of=original)
                replicas.append(trial)
    return {"plan_id": "S07-ollama-seed-replay-v1", "requires_prior_plan_id": main["plan_id"],
            "scope": "optional_paired_reproducibility_only_no_pooled_frequencies", "planned": len(replicas),
            "rows": replicas}


def operations():
    main = build()
    replay = seed_replay_plan(main)
    assert len(main["rows"]) == len(set(r["id"] for r in main["rows"])) == 144
    assert len({r["seed"] for r in main["rows"]}) == 144
    assert len({r["prompt"] for r in main["rows"]}) == 6
    grouped = {}
    for trial in main["rows"]:
        key = (trial["cell_id"], trial["config_overrides"]["temperature"])
        grouped[key] = grouped.get(key, 0) + 1
    assert len(grouped) == 12 and set(grouped.values()) == {12}
    assert len(replay["rows"]) == 12
    return (("plan.json", main), ("plan-seed-replay.optional.json", replay))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Create files exclusively; never overwrite")
    options = parser.parse_args()
    for filename, obj in operations():
        path = HERE / filename
        if options.write:
            with path.open("x", encoding="utf-8") as f:
                json.dump(obj, f, ensure_ascii=False, indent=2)
                f.write("\n")
        else:
            assert json.loads(path.read_text(encoding="utf-8")) == obj, f"Frozen plan mismatch: {path.name}"
        print(f"{filename}: validated {obj['planned']} planned calls; made no requests.")

