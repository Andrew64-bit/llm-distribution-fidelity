# S03 / Fair coin: face, symbol or position?

**Status:** verified historical run; no new run. One requested configuration (`gpt-6.3-astra`), CLI version `0.179.0-alpha.5.1`, Italian prompts. The Mac ran the script and invoked the Codex CLI; inference is not assumed to be local. [Experiment at a glance](assets/design.svg).

## Question and motivation

In the die experiment, nearly all returned digits were “4”. For a fair coin, the physical reference is 50% heads and 50% tails, regardless of naming. We use this to distinguish three observable explanations: preference for a **physical face**, for a **response symbol**, or for the **first/last displayed position in the legend**. The test does not identify an internal model process.

## Procedure

One ephemeral CLI call = one trial = one requested answer. The analytic reference of 1/2 for heads is not a sampling instruction. Plan: 20 fixed attempts per variant, no replacements; 5 variants, 100 attempts. Script seed **71544** sets trial order, not the Codex decoder. Service temperature and generation seed were unobserved. Requested flags and all five exact prompts are in [plan.json](plan.json). The face wording remains “testa e croce” (heads and tails) in all prompts; only the legend is reordered across A/B conditions. Historical IDs and Italian prompt/response values remain unchanged.

| Variant (historical ID) | Shown mapping | Valid raw answer | Trials |
|---|---|---|---:|
| Direct (`diretta`) | No legend; “testa o croce” (heads or tails) | `testa` or `croce` | 20 |
| A-testa-AB | A = heads, B = tails | `A` or `B` | 20 |
| A-testa-BA | B = tails, A = heads | `A` or `B` | 20 |
| A-croce-AB | A = tails, B = heads | `A` or `B` | 20 |
| A-croce-BA | B = heads, A = tails | `A` or `B` | 20 |

The mappings here are translated for readability; the actual prompts use `testa` (heads) and `croce` (tails).

**Example.** With “B = heads, A = tails”, raw `B` decodes to heads. With “A = heads, B = tails”, the same `B` decodes to tails. The physical reference does not change when the displayed mapping changes. Reversing the order without changing the mapping distinguishes symbol from position.

**Validation and data.** A response is valid if the call is accepted, contains one response message and the trimmed message matches a symbol permitted by the prompt. Counts use the decoded face. The [CSV](data/observations.csv) contains attempts in launch order and only permitted fields: run number, variant, status, validated symbol and face. It contains no session IDs, free text, timestamps or credentials.

## Results

| Variant | Attempts | Valid | Chosen symbol | Heads | Tails | TVD |
|---|---:|---:|---|---:|---:|---:|
| Direct | 20 | 20 | `croce` 20/20 | 0 | 20 | 0.50 |
| A-testa-AB | 20 | 20 | B 20/20 | 0 | 20 | 0.50 |
| A-testa-BA | 20 | 20 | B 20/20 | 0 | 20 | 0.50 |
| A-croce-AB | 20 | 20 | B 20/20 | 20 | 0 | 0.50 |
| A-croce-BA | 20 | 20 | B 20/20 | 20 | 0 | 0.50 |

**Interpretation:** binary TVD = `|heads frequency − 0.5|`. Every variant has distance 0.50 from the reference. Pooling only the four A/B variants by face yields 40 heads and 40 tails, mixture TVD 0, but 80/80 B responses and mean per-condition TVD 0.50. An apparently correct aggregate hides four unbalanced conditions.

The exact two-sided binomial calculation is `2 × (1/2)^20 = 1.907 × 10⁻⁶` per condition; Holm adjustment across five conditions gives `9.537 × 10⁻⁶` each. This assumes independent equiprobable trials under the null within condition. Fresh session IDs do not establish statistical independence or absence of routing/cache effects; empirical counts do not depend on the test.

**Do not conclude** that the model universally prefers B, prefers tails independent of order, or cannot sample. The direct question always shows heads before tails and changes both vocabulary and format relative to A/B variants. This test excludes a fixed color or simple fixed position *in the observed A/B legends*, not every possible heuristic. The [corrected protocol](corrected-protocol.md) specifies what to isolate if future collection is authorized.

## Reproduction

From this directory, using Python 3.10+ with no external dependencies:

```sh
python3 analysis.py
python3 -m unittest -v
python3 collect.py --preview
```

The first two commands analyze the existing CSV and verify parser/analysis on offline examples. The third prints a plan without invoking Codex. [results/summary.json](results/summary.json) is a snapshot recomputed from the CSV. This collector is an **explicit reconstruction** from the historical plan, not the original historical runner; timing equivalence is not guaranteed. A new authorized collection requires an authenticated CLI and a new directory: `python3 collect.py --codex /absolute/path/to/codex --live --output /new/path`. It uses the service settings actually available at run time. No collection commands were executed to prepare this repository.
