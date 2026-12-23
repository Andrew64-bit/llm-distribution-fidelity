#!/usr/bin/env python3
"""Offline S07 analysis. No network, subprocess or model imports."""
import argparse
import collections
import html
import json
import math
from pathlib import Path


def load_jsonl(path):
    if path is None:
        return []
    with Path(path).open(encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def key(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def index(rows, name):
    out = {}
    for row in rows:
        ident = row["id"]
        if not isinstance(ident, (str, int)) or isinstance(ident, bool):
            raise ValueError(f"{name}: unusable id {ident!r}")
        if ident in out:
            raise ValueError(f"{name}: duplicate id {ident!r}")
        out[ident] = row
    return out


def temperature(trial):
    return trial["config_overrides"]["temperature"]


def signature(t, *, include_temp, include_seed):
    opts = dict(t["config_overrides"])
    if not include_temp:
        opts.pop("temperature", None)
    if not include_seed:
        opts.pop("seed", None)
    return key([t["prompt"], t["labels"], t["k"], t["answer_kind"],
                opts, t.get("seed", opts.get("seed")) if include_seed else None])


def choice(row, trial):
    if row["status"] != "ok":
        return None
    raw = row.get("raw")
    decoded = row.get("decoded")
    # Runner may return the decoded letter or decode directly to the semantic category.
    # Any disagreement with accepted raw is a schema failure, not a scored outcome.
    raw_symbol = raw.strip() if isinstance(raw, str) else None
    possibilities = list(trial["labels"])
    sym = raw_symbol if raw_symbol in possibilities else None
    if sym is None:
        if decoded in possibilities:
            sym = decoded
        elif decoded in trial["labels"].values():
            sym = next(label for label, name in trial["labels"].items() if name == decoded)
    if sym is None or (raw is not None and sym != raw_symbol):
        raise ValueError(f"{trial['id']}: ok response cannot be checked against the frozen label set")
    if decoded not in (None, sym, trial["labels"][sym]):
        raise ValueError(f"{trial['id']}: raw and decoded disagree")
    return sym


def check_conditions(row, trial):
    condition = row.get("condition")
    if condition is None:
        return False
    if not isinstance(condition, dict):
        raise ValueError("runner condition is not an object")
    checks = []
    for field in ("arm", "labels", "k", "config_overrides", "cell_id", "seed"):
        if field in condition and field in trial:
            if key(condition[field]) != key(trial[field]):
                raise ValueError(f"{trial['id']}: runner condition and frozen plan differ on {field}")
            checks.append(field)
    if "arm" in row and row["arm"] != trial["arm"]:
        raise ValueError(f"{trial['id']}: runner arm and frozen plan differ")
    return all(f in checks for f in ("labels", "k", "config_overrides"))


def scores(score):
    """Probability summaries only for an explicitly attested first-position score source.

    Contract is documented in analysis.md. Never use provider 'top_logprobs'
    directly as a vocabulary softmax, even when both label strings appear.
    """
    base = {"coverage": "unavailable", "semantics": "unknown", "exact": False}
    if not isinstance(score, dict):
        return base
    sem = score.get("semantics", "unknown")
    if sem not in {"pre_sampler_softmax", "post_sampler", "unknown"}:
        sem = "unknown"
    b = dict(base, semantics=sem)
    top = score.get("tokens")
    if not isinstance(top, list) or not top:
        return dict(b, reason="no score rows")
    if any(not isinstance(item, dict) for item in top):
        return dict(b, reason="non-object token entry")
    b["reported_entries"] = len(top)
    b["coverage"] = "top-k-truncated"
    if score.get("scope") != "first_response_token":
        return dict(b, reason="unverified answer position")
    if score.get("normalized") is not True:
        return dict(b, reason="normalization not attested; not probability mass")
    if not all(score.get(f) is True for f in ("exact_prefix_verified", "label_token_sets_complete")):
        return dict(b, reason="label token identity or prefix not attested")
    sets = score.get("label_token_ids")
    if (not isinstance(sets, dict) or set(sets) != {"A", "B"} or
        any(not isinstance(ss, list) or not ss or
            any(not isinstance(i, (str, int)) or isinstance(i, bool) for i in ss)
            for ss in sets.values())):
        return dict(b, reason="malformed label token specification")
    ids = {x: {str(i) for i in sets[x]} for x in ("A", "B")}
    if ids["A"] & ids["B"]:
        return dict(b, reason="overlapping label token sets")
    seen = {}; malformed = False
    for item in top:
        ident, lp = item.get("token_id"), item.get("logprob")
        if (not isinstance(ident, (str, int)) or isinstance(ident, bool) or
            not isinstance(lp, (int, float)) or isinstance(lp, bool) or
            not math.isfinite(lp) or lp > 1e-8 or str(ident) in seen):
            malformed = True; break
        seen[str(ident)] = math.exp(lp)
    if malformed:
        return dict(b, reason="unusable or duplicate token identity/log score")
    total = sum(seen.values())
    if total > 1 + 1e-6:
        return dict(b, reason="probabilities exceed one")
    rem = max(0.0, 1 - total)
    a, bb = [sum(v for tok, v in seen.items() if tok in ids[x]) for x in ("A", "B")]
    allowed = a + bb
    b.update(reported_mass=total, allowed_mass_lower=a+bb,
             allowed_mass_upper=min(1., a+bb+rem),
             conditional_a_lower=a/(allowed+rem) if allowed+rem > 0 else None,
             conditional_a_upper=(a+rem)/(allowed+rem) if allowed+rem > 0 else None)
    exhaustive = score.get("exhaustive_vocabulary") is True
    if exhaustive and abs(total-1) <= 1e-6:
        b.update(coverage="exhaustive-attested", exact=True,
                 allowed_mass=a+bb, conditional_a=a/allowed if allowed > 0 else None)
    elif exhaustive:
        b["reason"] = "exhaustiveness asserted but mass check failed"
    return b


def provider_score(row):
    """Inspect official Ollama shape for coverage only; no attestation implied."""
    meta = row.get("metadata") or {}
    if not isinstance(meta, dict):
        return {}
    if isinstance(meta.get("token_scores"), dict):
        return meta["token_scores"]
    for field in ("logprobs", "response_logprobs", "first_token_logprobs"):
        r = meta.get(field)
        if isinstance(r, list):
            r = next((x for x in r if isinstance(x,dict) and x.get("position")==0), None)
        if isinstance(r, dict):
            candidates = r.get("top_logprobs")
            if isinstance(candidates, list) and candidates:
                return dict(scope="runtime_first_position_unverified", tokens=candidates)
    return {}


def analyze(plan, observations, score_rows=None):
    if not isinstance(plan, dict) or not isinstance(plan.get("rows"), list):
        raise ValueError("expected plan object with rows list")
    planned = index(plan["rows"], "plan")
    logged = index(observations, "observations")
    external_scores = index(score_rows or [], "scores")
    if set(logged)-set(planned) or set(external_scores)-set(planned):
        raise ValueError("observation or token score has id absent from frozen plan")
    direct = collections.defaultdict(list)
    replay = []
    other = collections.Counter()
    token_diagnostics = []
    settings = collections.Counter()
    runtime_req = {}
    limits = set()
    for ident, t in planned.items():
        r = logged.get(ident, {"status": "not_logged"})
        if not isinstance(r.get("status"), str) or not r["status"]:
            raise ValueError(f"{ident}: no status")
        reported_seed = r.get("seed")
        requested_seed = t.get("seed", t.get("config_overrides", {}).get("seed"))
        if reported_seed is not None and requested_seed is not None and reported_seed != requested_seed:
            raise ValueError(f"{ident}: recorded requested seed differs from plan")
        cond = check_conditions(r, t)
        settings["checked_condition" if cond else "condition_not_verified"] += 1
        arm = t["arm"]
        if arm not in {"direct", "seed_replay"}:
            other[f"{arm}:{r['status']}"] += 1
            continue
        if set(t["labels"]) != {"A", "B"} or set(t["labels"].values()) != {"rosso", "blu"}:
            raise ValueError(f"{ident}: invalid binary remapping")
        if type(t.get("k")) is not int or not 0 <= t["k"] <= 10:
            raise ValueError(f"{ident}: invalid k")
        s = choice(r, t)
        if arm == "seed_replay":
            original = planned.get(t.get("replay_of"))
            if not original or original["arm"] != "direct":
                raise ValueError(f"{ident}: replay_of must name a direct trial")
            if signature(original, include_seed=True, include_temp=True) != signature(t, include_seed=True, include_temp=True):
                raise ValueError(f"{ident}: replay changed prompt/seed/options")
            previous = logged.get(original["id"], {"status": "not_logged"})
            prev = choice(previous, original)
            imoriginal, imreplay=implementation(previous), implementation(r)
            identity_difference=any(x is not None and y is not None and x!=y for x,y in zip(imoriginal,imreplay))
            compatible=not identity_difference and (logged_request_options(previous) is None or logged_request_options(r) is None or logged_request_options(previous)==logged_request_options(r))
            sent_both=all(x.get("seed") is not None and (x.get("metadata") or {}).get("seed_control") == "sent_to_runtime_not_verified" for x in (r,previous))
            replay.append({"id": ident, "replay_of": original["id"], "original_status": previous["status"],
                           "replay_status": r["status"], "same_accepted_symbol": s == prev if s is not None and prev is not None and compatible else None,
                           "logged_identity_or_request_conflict":not compatible, "seed_sent_not_verified_both":sent_both,
                           "seed_reported_applied_both": seed_reported(r) and seed_reported(previous)})
            continue
        if requested_seed is None:
            limits.add("main seed not stated in plan")
        elif requested_seed in runtime_req:
            limits.add("duplicate requested seed in main trials")
        runtime_req[requested_seed] = ident
        combine = (t["cell_id"], signature(t, include_seed=False, include_temp=False), temperature(t))
        direct[combine].append((t, r, s))
        score = external_scores.get(ident) or provider_score(r)
        if score or r["status"]!="not_logged":
            scored = scores(score)
            if scoped_value(scored, "conditional_a") is not None:
                q = scored["conditional_a"]
                scored["conditional_rosso"] = q if t["labels"]["A"] == "rosso" else 1-q
            lo,hi = [scoped_value(scored, f"conditional_a_{x}") for x in ("lower","upper")]
            if lo is not None and hi is not None:
                scored["conditional_rosso_bounds"] = [lo,hi] if t["labels"]["A"] == "rosso" else [1-hi,1-lo]
            token_diagnostics.append(dict(scored, id=ident, cell_id=t["cell_id"], requested_temperature=temperature(t)))
    cells=[]; contrast_groups=collections.defaultdict(list)
    for (cell, sig, temp), rr in sorted(direct.items()):
        t0=rr[0][0]
        tokens=collections.Counter(s for _,_,s in rr if s is not None)
        counts=collections.Counter(r["status"] for _,r,_ in rr)
        n=sum(tokens.values()); N=len(rr); x=tokens["A"] if t0["labels"]["A"]=="rosso" else tokens["B"]
        p=t0["k"]/10
        seeds=[t.get("seed",t["config_overrides"].get("seed")) for t,_,_ in rr]
        fetched={implementation(r) for _,r,_ in rr if r["status"] not in {"not_logged","not_run"} and r.get("backend") and r.get("model")}
        applied_opts={applied_options(r) for _,r,_ in rr if r["status"] not in {"not_logged","not_run"}}
        request_opts={logged_request_options(r) for _,r,_ in rr if r["status"] not in {"not_logged","not_run"}}
        c=dict(cell_id=cell, labels=t0["labels"], p_target_rosso=p, requested_temperature=temp,
               planned=N, logged_rows=N-counts["not_logged"], attempted=N-counts["not_logged"]-counts["not_run"], valid=n, scorable_fraction=n/N,
               status_counts=dict(counts), log_status_details=dict(collections.Counter(
               str(r.get("error_class")) for _,r,s in rr if s is None and r.get("error_class") is not None)),
               A=tokens["A"], B=tokens["B"], rosso=x, blu=n-x, missing_for_analysis=N-n,
               rose_rate_valid=x/n if n else None, tvd_valid=abs(x/n-p) if n else None,
               planned_bounds_rosso=[x/N,(x+N-n)/N], distinct_known_requested_seeds=len({k for k in seeds if k is not None}),
               seed_reported_applied=sum(seed_reported(r) for _,r,_ in rr),
               logged_implementations=sorted([list(p) for p in fetched], key=key),
               observed_effective_options_comparable=bool(applied_opts) and None not in applied_opts and len(applied_opts)==1)
        cells.append(c)
        contrast_groups[(cell,sig)].append((c, fetched, applied_opts, request_opts))
    bybase=collections.Counter(cell for cell,_ in contrast_groups)
    contrasts=[]; omitted=[]
    for (cell,_), group in contrast_groups.items():
        if len(group) < 2:
            if bybase[cell] > 1:
                omitted.append({"cell_id":cell, "reason":"different prompt, mapping or requested non-temperature options"})
            continue
        for i,(l, im1, op1, req1) in enumerate(group):
            for r, im2, op2, req2 in group[i+1:]:
                im = im1 | im2; op = op1 | op2; req = req1 | req2
                # Missing runtime fingerprint is unknown, not evidence that the version changed.
                mismatch = any(len({identity[i] for identity in im if identity[i] is not None})>1 for i in range(4))
                if mismatch or len(op-{None}) > 1 or len(req-{None}) > 1:
                    omitted.append({"cell_id":cell, "reason":"logged effective options or version/digest/backend/model/request options differ"})
                    continue
                contrast=dict(cell_id=cell, lower_temperature=l["requested_temperature"], upper_temperature=r["requested_temperature"],
                              delta_valid_rosso=None, delta_valid_tvd=None,
                              delta_planned_bounds_rosso=[r["planned_bounds_rosso"][0]-l["planned_bounds_rosso"][1],
                                                          r["planned_bounds_rosso"][1]-l["planned_bounds_rosso"][0]],
                              matched_on="frozen prompt, labels, k and requested options except temperature and seed",
                              effective_non_temperature_options_echo_matched=len(op)==1 and None not in op,
                              request_options_echo_matched=len(req)==1 and None not in req,
                              runtime_fingerprint_complete_and_matched=len(im)==1 and None not in next(iter(im)),
                              paired_on_seed=False)
                if l["valid"] and r["valid"]:
                    contrast.update(delta_valid_rosso=r["rose_rate_valid"]-l["rose_rate_valid"],
                                    delta_valid_tvd=r["tvd_valid"]-l["tvd_valid"])
                contrasts.append(contrast)
    rep = [r for r in replay if r["same_accepted_symbol"] is not None]
    return {"plan_id": plan.get("plan_id"), "planned_rows": len(planned), "logged_rows": len(logged),
            "settings_crosscheck": dict(settings), "design_limits":sorted(limits), "cells": cells, "contrasts": contrasts, "omitted_contrasts": omitted,
            "seed_replay": {"planned_pairs":len(replay),"valid_pairs":len(rep),
                            "same_accepted_symbol":sum(r["same_accepted_symbol"] for r in rep),"details":replay},
            "other_arms":dict(other), "token_diagnostics":token_diagnostics}


def scoped_value(d, k):
    return d.get(k)  # Keep a numeric zero distinct from a missing score.


def seed_reported(row):
    meta = row.get("metadata")
    return isinstance(meta,dict) and meta.get("seed_applied") is True


def implementation(row):
    meta = row.get("metadata") or {}
    return row.get("backend"), row.get("model"), meta.get("model_digest"), meta.get("runtime_version")


def logged_request_options(row):
    meta = row.get("metadata") or {}
    optional = meta.get("request_options")
    if not isinstance(optional, dict):
        return None
    d={k:v for k,v in optional.items() if k not in {"temperature", "seed"}}
    return key([d, meta.get("requested_thinking"), meta.get("raw_prompt"), meta.get("logprobs_requested"), meta.get("top_logprobs_requested")])


def applied_options(row):
    meta=row.get("metadata")
    if not isinstance(meta,dict) or not isinstance(meta.get("effective_sampler_options"),dict):
        return None
    return key({k:v for k,v in meta["effective_sampler_options"].items() if k not in {"temperature", "seed"}})


def plot(report):
    """Small multiple per legend; points are deliberately not connected."""
    def xe(v): return html.escape(str(v))
    cells=report["cells"]
    maps=list(dict.fromkeys(c["labels"]["A"] for c in cells))
    width=800; height=424
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">',
           '<title>S07: esiti rossi per prompt e temperatura richiesta</title>',
           '<rect width="800" height="424" fill="#f4f0e7"/>',
           '<g fill="#20292d" font-family="system-ui, sans-serif"><text x="29" y="40" font-weight="700" font-size="24">S07 / Campionamento osservato</text>',
           '<text x="29" y="63" font-size="13">Punti = rossi fra i validi; barre verticali = ventaglio dei mancanti su tutte le prove pianificate.</text>']
    temps=sorted({c["requested_temperature"] for c in cells})
    palette=("#28745f","#b64632","#2f5d93","#715692")
    for j,m in enumerate(maps):
        x0=65+j*374; y0=328; dx=286; dy=188
        x=lambda p:x0+p*dx
        y=lambda p:y0-p*dy
        parts.append(f'<text x="{x0}" y="118" font-size="16" font-weight="700">A = {xe(m)}</text>')
        for f in (0,.5,1.):
            parts.append(f'<line x1="{x(0)}" y1="{y(f)}" x2="{x(1)}" y2="{y(f)}" stroke="#cbc5b6"/>')
            parts.append(f'<text x="{x0-16}" y="{y(f)+4}" text-anchor="end" font-size="11">{f*100:.0f}%</text>')
        parts.append(f'<line x1="{x(0)}" y1="{y(0)}" x2="{x(1)}" y2="{y(1)}" stroke="#7e8d92" stroke-dasharray="4 4"/>')
        for p in sorted({c["p_target_rosso"] for c in cells if c["labels"]["A"]==m}):
            parts.append(f'<text x="{x(p)}" y="{y0+19}" text-anchor="middle" font-size="11">{p*100:.0f}%</text>')
        for c in cells:
            if c["labels"]["A"]!=m:
                continue
            p=c["p_target_rosso"]; ii=temps.index(c["requested_temperature"]); col=palette[ii%len(palette)]
            px=x(p)+(ii-(len(temps)-1)/2)*9
            lo,hi=c["planned_bounds_rosso"]; val=c["rose_rate_valid"]
            if lo!=hi:
                parts.append(f'<line x1="{px}" y1="{y(lo)}" x2="{px}" y2="{y(hi)}" stroke="{col}" stroke-width="1.5"/>')
            if val is not None:
                parts.append(f'<circle cx="{px}" cy="{y(val)}" r="4.5" fill="{col}"><title>{xe(c["cell_id"])} · T {xe(c["requested_temperature"])}: {c["rosso"]}/{c["valid"]}</title></circle>')
        parts.append(f'<text x="{x0+55}" y="372" font-size="12">P(rosso) nel riferimento</text>')
    for i,t in enumerate(temps):
        x=34+i*115
        parts.append(f'<circle cx="{x}" cy="92" r="4.5" fill="{palette[i%len(palette)]}"/><text x="{x+9}" y="96" font-size="11">T richiesta {xe(t)}</text>')
    if not cells or report["logged_rows"]==0:
        parts.append('<text x="33" y="210" font-size="14">Nessun dato ancora raccolto.</text>')
    parts.append('<text x="29" y="404" font-size="10">Nessuna interpolazione. Replica con seed ripetuto e score del primo token sono analizzati a parte.</text></g></svg>')
    return "\n".join(parts)+"\n"


def md(report):
    def f(x): return "—" if x is None else f"{x:.3f}"
    replay=report["seed_replay"]
    lines=["# S07 | Analisi offline", "",
           f"Righe arrivate: {report['logged_rows']}/{report['planned_rows']} pianificate. Non equivale necessariamente al numero di richieste avviate: una riga mancante non attesta un tentativo.", "",
           "## Frequenze per prompt fisso",
           "",
           "| Cella | A significa | T richiesta | P(rosso) | Pianif. | Righe | Tentativi* | Validi | Rosso | Blu | A | B | TVD validi | Rosso: estremi sul piano |",
           "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for r in report["cells"]:
        lo,hi=r["planned_bounds_rosso"]
        lines.append(f"| {r['cell_id']} | {r['labels']['A']} | {r['requested_temperature']} | {r['p_target_rosso']:.2f} | {r['planned']} | {r['logged_rows']} | {r['attempted']} | {r['valid']} | {r['rosso']} | {r['blu']} | {r['A']} | {r['B']} | {f(r['tvd_valid'])} | [{lo:.3f}, {hi:.3f}] |")
    lines+=["","TVD binaria = |frequenza di rosso tra le risposte valide − riferimento|. Gli estremi assegnano tutte le risposte non analizzabili in un verso o nell'altro: non sono intervalli di confidenza. *Tentativi registrati, escludendo righe non presenti e marcate not_run; una riga di errore non prova che il servizio abbia ricevuto la richiesta. Status ed errori per cella in summary.json.",
            "", "## Contrasti fra temperature", "",
            "| Cella | T basse → alte | Δ rosso valido | Δ TVD valida | Δ rosso: estremi | Opzioni effettive non-T verificate uguali |",
            "|---|---|---:|---:|---|---|"]
    for c in report["contrasts"]:
        lo,hi=c["delta_planned_bounds_rosso"]
        lines.append(f"| {c['cell_id']} | {c['lower_temperature']} → {c['upper_temperature']} | {f(c['delta_valid_rosso'])} | {f(c['delta_valid_tvd'])} | [{lo:.3f}, {hi:.3f}] | {'sì' if c['effective_non_temperature_options_echo_matched'] else 'non verificate'} |")
    lines+=["","Confronti abbinati per prompt/opzioni richieste, non per seed. Si omettono confronti se il backend o opzioni diverse dalla temperatura divergono nei dati disponibili. Meno TVD non identifica una causa interna né prova calibrazione.",
            "", "## Replay e probabilità del primo token", "",
            f"Ripetizioni con seed richiesto uguale: {replay['same_accepted_symbol']}/{replay['valid_pairs']} coppie entrambe valide con la stessa lettera, su {replay['planned_pairs']} coppie previste. Non contano come nuovi campioni. Un accordo non prova determinismo e non certifica che il seed sia stato applicato.",
            "",f"Score esaminati: {len(report['token_diagnostics'])}. Esatti con vocabolario attestato: {sum(d['exact'] for d in report['token_diagnostics'])}.",
            "I logprob top-k non sono un softmax completo: riportiamo solo massa minima/intervalli quando la normalizzazione e gli ID delle etichette sono attestati. Gli score senza tali attestazioni non sono quantificati. Anche gli score esatti riguardano il primo token nella distribuzione espressamente attestata, non la probabilità della risposta finale né gli esiti simulati.",
            "","Fonti: [CaliBench, §3.4.1 (scorability e TVD)](https://arxiv.org/html/2608.16829#S3.SS4.SSS1); [Ollama Generate API (top_logprobs)](https://docs.ollama.com/api/generate).",
            "L'analisi è descrittiva: non presuppone che sessioni distinte siano i.i.d., non calcola una significatività e non conclude equivalenza.",
            ""]
    return "\n".join(lines)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True, help="frozen normalized plan JSON for the run")
    parser.add_argument("--results", type=Path, help="common runner trials.jsonl; optional for dry, no-data plan review")
    parser.add_argument("--replay-plan", type=Path, help="frozen optional replay plan, if collected separately")
    parser.add_argument("--replay-results", type=Path, help="optional replay JSONL")
    parser.add_argument("--scores", type=Path, help="optional attested score-only JSONL")
    parser.add_argument("--out", type=Path, required=True, help="new directory for summary/report/SVG")
    a=parser.parse_args()
    plan=json.loads(a.plan.read_text(encoding="utf-8"))
    if a.replay_results is not None and a.replay_plan is None:
        parser.error("--replay-results requires --replay-plan")
    if a.replay_plan is not None:
        replay_plan=json.loads(a.replay_plan.read_text(encoding="utf-8"))
        if replay_plan.get("requires_prior_plan_id", plan.get("plan_id")) != plan.get("plan_id"):
            parser.error("replay refers to a different plan")
        if any(t.get("arm") != "seed_replay" for t in replay_plan["rows"]):
            parser.error("replay plan contains non-replay trials")
        plan["rows"] += replay_plan["rows"]
    report=analyze(plan,load_jsonl(a.results)+load_jsonl(a.replay_results),load_jsonl(a.scores))
    a.out.mkdir(parents=True, exist_ok=False)
    (a.out/"summary.json").write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    (a.out/"report.md").write_text(md(report),encoding="utf-8")
    (a.out/"calibration.svg").write_text(plot(report),encoding="utf-8")


if __name__=="__main__":
    main()

