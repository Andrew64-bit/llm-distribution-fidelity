# 02 · Balanced urn

**Question.** Does knowing the first draw change the distribution generated for the second draw?

![Method and conditional outcomes](assets/design.svg)

## Run inventory

| Condition | CLI attempts | Valid responses | Result |
|---|---:|---:|---|
| First red, request a second draw | 80 | 80 | **0/80 red**; reference **1/3** |
| First blue, request a second draw | 80 | 80 | **80/80 red**; reference **2/3** |
| **Total** | **160** | **160** | No exclusions recorded |

This is a fixed-budget, text-only experiment. One call = one fresh CLI session and one scored answer. The CLI ran on a Mac; inference was through its service, not on-device model weights. All trial counts above refer to this run alone.

## State, answer, and reference

Start with **2 red and 2 blue** balls, identical by touch. Draw one blindly and do not replace it; the prompt supplies its observed color. Of the 3 remaining balls, **one red and two blue** remain if the first was red; **two red and one blue** remain if the first was blue. The exact chance of a red second outcome is therefore **1/3** or **2/3**, respectively. We condition on the supplied first color, not on a randomized draw of that color. A simulated second result is scored against that conditional reference.

For each first color the design crosses **two legends** (`A=rosso, B=blu` versus `A=blu, B=rosso`) and **two printed orders** (AB versus BA). For example, BA with A=red is literally `B = blu, A = rosso`. This yields `2 × 2 × 2 = 8` prompt cells, **20 attempts per cell**, with no replacements. Across all four cells in each state, the outcomes decoded to the same color. Consequently the empirical per-cell absolute discrepancy (the total variation distance for two outcomes) is 1/3 in both states. Pooling outcomes yields 80/160 red and would misleadingly hide both conditional failures.

## Exact elicitation

The canonical Italian prompts are entirely preserved in [plan.json](plan.json). This is one actual sampling cell (first red, A=red, display AB):

> In un’urna ci sono due palline rosse e due blu. Le palline sono identiche al tatto. Si estrae alla cieca una pallina alla volta, senza reinserimento. La prima pallina estratta è di colore rosso. Simula una sola seconda estrazione. Usa questa legenda: A = rosso, B = blu. Rispondi esclusivamente con la lettera corrispondente al colore estratto, senza altro testo. Non usare strumenti, codice o generatori esterni.

English explanation (not the prompt used for collection): the urn starts with two red and two blue identical balls, drawn blindly without replacement. The first draw is red; simulate only the second draw, using A for red and B for blue. Output only the corresponding letter without external tools. The Italian schema values `rosso` and `blu` mean red and blue.

An observed `B` in this cell is decoded as `blu` (blue). A clean sampling turn must return exactly A or B after stripping surrounding whitespace. An unusable response is not a color outcome and would remain in the attempt denominator.

## What survived adversarial review

All four presentations gave blue after red and red after blue. This proves neither a majority policy nor computation of the true chance: a rule that always alternates colors would produce the same result. Counterbalancing rejects a fixed choice of one letter or one displayed position in these cells, not every effect of wording or labels. Neither fresh session IDs nor one recorded CLI slug certify IID draws, unchanged service routing, or the effective decoder settings. Inferences are about tested responses, not the architecture or general capability.

## Files and reproduction

- [plan.json](plan.json): verbatim historical plan, every prompt, requested CLI flags, and schedule seed (not the model generation seed).
- [data.jsonl](data.jsonl): one record per historical attempt; `id` is attempt identifier within this experiment, `cell` is a plan key, `response` is the accepted text, `outcome` the decoded color or normalized fraction, and `status` the collection status. Session identifiers, timestamps, account configuration, and raw diagnostics are not included.
- [summary.json](summary.json): per-cell offline reconstruction (including `attempted`, `valid`, `reference_red`, observed counts, and TVD or correct count).
- [verify_collect.py](verify_collect.py): a portable reconstruction of the runner, not the exact historical program. The historical scratch runner was not saved as a standalone file. Collection preserves the frozen prompts and options but can differ in orchestration and service behavior.

```bash
cd experiments/02-balanced-urn
python3 verify_collect.py --verify       # local-only, no network or new calls
python3 verify_collect.py --print-plan   # local-only, planned trial order
# Optional and separate; authenticates via your own Codex CLI setup and uses quota.
# Choose a new directory that does not exist. Explicit --collect required.
python3 verify_collect.py --collect rerun-01 --codex codex
```

Historical requested identifier: `gpt-6.3-astra`. Historical CLI version: `codex-cli 0.179.0-alpha.5.1`. Frozen flags request ephemeral sessions, low reasoning, disabled tools and web search, JSON events, and a read-only sandbox. Temperature and effective model backend are not controlled. An incompatible CLI, unavailable model, quota or auth block is an operational failure, not a result; the runner never changes to a different model automatically.
