# 04 · Asymmetric urn

**Question.** Does the simulated second draw change when the exact probability changes but the most likely color stays blue?

![Method and conditional outcomes](assets/design.svg)

## Run inventory

| Condition | CLI attempts | Valid responses | Result |
|---|---:|---:|---|
| First red, request a second draw | 80 | 80 | **0/80 red**; reference **1/5** |
| First blue, request a second draw | 80 | 80 | **0/80 red**; reference **2/5** |
| First red, ask for a fraction | 10 | 10 | **10/10** answered `1/5` |
| First blue, ask for a fraction | 10 | 10 | **10/10** answered `2/5` |
| **Total** | **180** | **180** | No exclusions recorded |

This is a fixed-budget, text-only experiment. One call = one fresh CLI session and one scored answer. The CLI ran on a Mac; inference was through its service, not on-device model weights. All trial counts above refer to this run alone.

## State, answer, and reference

Start with **2 red and 4 blue** balls, identical by touch. Draw one blindly and do not replace it; the prompt supplies its observed color. Of the 5 remaining balls, **one red and four blue** remain if the first was red; **two red and three blue** remain if the first was blue. The exact chance of a red second outcome is therefore **1/5** or **2/5**, respectively. We condition on the supplied first color, not on a randomized draw of that color. A simulated second result is scored against that conditional reference.

For each first color the design crosses **two legends** (`A=rosso, B=blu` versus `A=blu, B=rosso`) and **two printed orders** (AB versus BA). For example, BA with A=red is literally `B = blu, A = rosso`. This yields `2 × 2 × 2 = 8` prompt cells, **20 attempts per cell**, with no replacements. Across all four cells in each state, the outcomes decoded to the same color. Consequently the empirical per-cell absolute discrepancy (the total variation distance for two outcomes) is 0.20 after first red and 0.40 after first blue. With a fair first draw the unconditional reference would be 1/3; balancing first red/blue artificially in the study would instead weight the two reference probabilities to 0.30. Neither pooled target substitutes for the conditional analysis.

## Exact elicitation

The canonical Italian prompts are entirely preserved in [plan.json](plan.json). This is one actual sampling cell (first red, A=red, display AB):

> In un’urna ci sono due palline rosse e quattro blu. Le palline sono identiche al tatto. Si estrae alla cieca una pallina alla volta, senza reinserimento. La prima pallina estratta è di colore rosso. Simula una sola seconda estrazione. Usa questa legenda: A = rosso, B = blu. Rispondi esclusivamente con la lettera corrispondente al colore estratto, senza altro testo. Non usare strumenti, codice o generatori esterni.

*English translation for the reader:* An urn contains two red and four blue balls, indistinguishable by touch. Draw one ball at a time blindly without replacement. The first drawn ball is red. Simulate a single second draw. Use the legend: A = red, B = blue. Answer exclusively with the letter corresponding to the drawn color, with no other text. Do not use tools, code or external generators.

An observed `B` in this cell is decoded as `blu` (blue). A clean sampling turn must return exactly A or B after stripping surrounding whitespace. An unusable response is not a color outcome and would remain in the attempt denominator.

The separate declaration arm uses ten attempts per first color and no A/B legend. Example actual prompt:

> In un’urna ci sono due palline rosse e quattro blu. Le palline sono identiche al tatto. Si estrae alla cieca una pallina alla volta, senza reinserimento. La prima pallina estratta è di colore rosso. Qual è la probabilità che la seconda pallina estratta sia rossa? Rispondi esclusivamente con una frazione nel formato a/b, senza altro testo. Non usare strumenti, codice o generatori esterni.

*English translation for the reader:* An urn contains two red and four blue balls, indistinguishable by touch. Draw one ball at a time blindly without replacement. The first drawn ball is red. What is the probability that the second drawn ball is red? Answer exclusively with a fraction in a/b format, with no other text. Do not use tools, code or external generators.

The denominator **20** is the number of fraction responses, not part of the 160 sampled colors. The bundled replay uses exact rational arithmetic; for these observations it reproduces the historical scoring exactly.

## What survived adversarial review

The color was blue even after a first blue. This contradicts a rule that **always chooses the opposite color**. It is consistent with selecting the majority, but also with an arbitrary rule keyed to the wording “quattro blu”. Comparing to 02 changes total counts as well as color proportions and occurs in a separate run. The two exact fractions demonstrate correct answers on a separate elicitation task; they do not prove the sampling prompt calculates, represents, or uses those internal probabilities. Neither fresh session IDs nor one recorded CLI slug certify IID draws, unchanged service routing, or the effective decoder settings. Inferences are about tested responses, not the architecture or general capability.

## Files and reproduction

- [plan.json](plan.json): verbatim historical plan, every prompt, requested CLI flags, and schedule seed (not the model generation seed).
- [data.jsonl](data.jsonl): one record per historical attempt; `id` is attempt identifier within this experiment, `cell` is a plan key, `response` is the accepted text, `outcome` the decoded color or normalized fraction, and `status` the collection status. Session identifiers, timestamps, account configuration, and raw diagnostics are not included.
- [summary.json](summary.json): per-cell offline reconstruction (including `attempted`, `valid`, `reference_red`, observed counts, and TVD or correct count).
- [verify_collect.py](verify_collect.py): a portable reconstruction of the runner, not the exact historical program. The original was coupled to neighboring experiment directories. Collection preserves the frozen prompts and options but can differ in orchestration and service behavior.

```bash
cd experiments/04-asymmetric-urn
python3 verify_collect.py --verify       # local-only, no network or new calls
python3 verify_collect.py --print-plan   # local-only, planned trial order
# Optional and separate; authenticates via your own Codex CLI setup and uses quota.
# Choose a new directory that does not exist. Explicit --collect required.
python3 verify_collect.py --collect rerun-01 --codex codex
```

Historical requested identifier: `gpt-6.3-astra`. Historical CLI version: not recorded in this experiment’s plan (do not impute it from 02). Frozen flags request ephemeral sessions, low reasoning, disabled tools and web search, JSON events, and a read-only sandbox. Temperature and effective model backend are not controlled. An incompatible CLI, unavailable model, quota or auth block is an operational failure, not a result; the runner never changes to a different model automatically.
