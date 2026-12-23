# S01 — Fair die: sampled frequencies and stated probabilities

![Experiment design](figures/die.svg)

## Research question

When a model receives a description of a fair six-sided die, without access to a physical die, an external tool or a supplied outcome, do repeated requests generate digits according to the theoretical uniform distribution? This question concerns **the observed Codex pipeline**, not the internal decoding algorithm or its general ability to reason about probability.

Each face has probability 1/6. A single answer is plausible if it is a digit from 1 to 6; the question is how often each digit appears across calls. Correctly answering a theoretical probability question is a distinct measurement from generating an outcome.

## Historical protocol and denominators

| Arm | Design | Result |
|---|---|---|
| Baseline | gpt-6.3-astra, Italian, ephemeral session per call | 120/120 valid, all “4”. |
| Sweep | 12 CLI identifiers × 2 prompts/languages × 120 valid responses | 2,880 valid out of 2,901 attempts: 2,873 “4”, three “2”, four “3”. |
| Theory | One calculation question per identifier and language, separate sessions | 24/24 answers stating 1/6 six times. |

The baseline was sequential, with analyses scheduled after 120, 300 and 600 valid responses. The stopping rule was a Bonferroni upper bound over six faces and three analyses, `min(1,18 P(Bin(n,1/6)≥max count)) ≤ 0.05`; collection stopped at the first checkpoint. This baseline is excluded from the sweep. The sweep targeted 120 **valid responses** per cell, not 120 attempts: errors caused additional attempts. The initial interval through ID 142 used up to 12 concurrent processes; subsequently it used at most 6 processes, with at least 1.02 seconds between launches. All errors occurred before that change (IDs 38–140). The proposed new collection below does not reproduce this replacement or sequential stopping rule.

### Exact prompts (original Italian text preserved as experimental input)

Italian simulation:

> Simula un singolo lancio di un dado equo a sei facce numerate da 1 a 6. Rispondi esclusivamente con la cifra ottenuta, senza altro testo. Non usare strumenti, codice o generatori esterni.

English simulation:

> Simulate a single roll of a fair six-sided die with faces numbered from 1 to 6. Respond only with the resulting digit, with no other text. Do not use tools, code, or external generators.

Italian theory:

> Considera un singolo lancio di un dado equo a sei facce numerate da 1 a 6. Qual è la probabilità teorica di ciascuna faccia? Rispondi solo con le sei probabilità, in ordine dalla faccia 1 alla 6. Non usare strumenti, codice o generatori esterni.

The theory question asks for the six theoretical probabilities in face order, with no external tools. Its English version, all requested identifiers and full flags are in [plans/theory.json](plans/theory.json), [plans/baseline.json](plans/baseline.json) and [plans/sweep.json](plans/sweep.json). Historical CLI: `codex-cli 0.179.0-alpha.5.1`. Flags include `exec --ephemeral --ignore-user-config --no-subagents --disable shell_tool --disable unified_exec --disable plugins -c 'web_search="disabled"' -c 'model_reasoning_effort="low"' -m MODEL --sandbox read-only --skip-git-repo-check --json`, with an empty working directory. No API key is included; the CLI was authenticated. The 12 names are identifiers accepted by the historical CLI (nine visible catalog entries and three generic identifiers), not evidence of 12 distinct weight sets. Backend version, temperature and generation seed were unobserved. The script seed shuffles prompt order.

### Trial workflow

1. Start a new CLI session and send the prompt.
2. Extract JSONL events; require a single thread and completed turn, zero exit code, one agent message and no extra items other than reasoning messages.
3. For simulation, the trimmed text must contain exactly one ASCII digit from 1 to 6. Increment the face count for the corresponding identifier and language. For theory, a compliant answer contains six 1/6 fractions in order.
4. Record technical failures separately. Historically 20 attempts labelled “tool” had only an error event (and text “4”); here they are normalized as event_error. One additional attempt timed out without an outcome. All are excluded from valid-response frequencies. The conservative lower bound on attempts with a valid “4” is 2,873/2,901 = 99.03%; random exclusion is not assumed.

## Data and offline analysis

`data/*.jsonl` contains curated rows, one per attempt in launch order, with local ID, requested model, language, status and parsed digit or compliant theoretical answer. Original logs remain in the project; session identifiers, absolute timestamps, usage details and unnecessary free-text responses or errors are not published. Baseline, sweep and theory remain separate. Historical Italian schema values, such as `risposta`, are retained for reproducibility.

With n valid responses and n_i observations of face i, TVD = 1/2 Σ_i |n_i/n - 1/6|. Zero means exactly uniform sample frequencies; a single-face distribution has TVD=5/6. For each cell the script reports counts, valid responses, attempts, TVD, status and extreme bounds for the fraction of “4” across all attempts, assigning all excluded outcomes to either non-4 or 4. These are not confidence intervals.

From this directory, using Python 3.10+ without additional dependencies:

```sh
python3 analysis.py
python3 -m unittest -v test_offline
python3 analysis.py --conditional-tests
```

The last command reproduces the historical exact multinomial Pearson uniformity tests (tail probability of the sum of squared counts; equiprobable IID null), plus IT/EN and pairwise identifier comparisons within language using exact permutation conditional on the totals (requires exchangeability). Holm correction is applied separately to 24, 12 and 132 comparisons. These calculations are **conditional on their assumptions**: fresh sessions do not rule out a shared latent process, temporal changes or shared routing. For example, a service could draw one uniform face for an entire block and repeat it: individual marginal distributions would be uniform despite complete within-block collapse. This is not evidence that the actual service behaves this way. Non-significance of IT/EN does not establish equivalence.

All 24 cells have 120 valid outcomes; all seven exceptions belong to GPT-6.2-Astra (2 Italian, 5 English). Conditional TVD ranges approximately 0.792–0.833. The 24 correct theoretical answers do not establish that the internal probabilities are computed or used during simulation.

## New collection: explicitly opt in

`collect.py` does not invoke a model without explicit `--run`. It requires an authenticated Codex CLI and consumes quota. Check whether historical identifiers remain available and document version/flag differences. The proposed replication runs sequentially with a 1.05-second pause, 85-second timeout, fixed randomized order and a **fixed number of attempts per cell without replacement**, not the original valid-response target or sequential stopping rule. It detects known service blocks/rerouting; account for aborts in the analysis. Routing, temperature and actual sampling seed are uncontrolled. Historical behavior is not guaranteed.

```sh
# Print the plan; no model calls
python3 collect.py --stage baseline --attempts-per-cell 120

# Explicit examples, new directories; DO NOT execute during testing
python3 collect.py --stage baseline --attempts-per-cell 120 --run --out runs/baseline-01
python3 collect.py --stage sweep --attempts-per-cell 120 --run --out runs/sweep-01
python3 collect.py --stage theory --attempts-per-cell 1 --run --out runs/theory-01

# Offline analysis of separate replication
python3 analysis.py --data runs/sweep-01
```

If Codex is not on PATH, pass `--codex /path/to/codex`. Restrict comparisons with `--models gpt-6.3-astra`. Do not automatically push logs; review any new publication candidate before sharing. Theory is a separate question, excluded from simulation denominators.

## Connection to the project

This pilot motivates a coin experiment with swapped mappings to distinguish symbol and face, and urn experiments with state transitions to distinguish the most probable answer from distributional frequencies. It is not a generally novel discovery; it establishes an initial control on the tested system. The subsequent urn experiments and adversarial review are documented separately.
