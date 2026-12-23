# S07 | Offline analysis

Logged rows: 144/144 planned. A missing row does not establish that a request was launched.

## Frequencies by fixed prompt

| Cell | A means | Requested T | P(red) | Planned | Rows | Attempts* | Valid | Red | Blue | A | B | Valid-only TVD | Red: planned bounds |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| k4-a-red | red | 0 | 0.40 | 12 | 12 | 12 | 12 | 0 | 12 | 0 | 12 | 0.400 | [0.000, 0.000] |
| k4-a-red | red | 1 | 0.40 | 12 | 12 | 12 | 12 | 1 | 11 | 1 | 11 | 0.317 | [0.083, 0.083] |
| k4-b-red | blue | 0 | 0.40 | 12 | 12 | 12 | 12 | 0 | 12 | 12 | 0 | 0.400 | [0.000, 0.000] |
| k4-b-red | blue | 1 | 0.40 | 12 | 12 | 12 | 12 | 6 | 6 | 6 | 6 | 0.100 | [0.500, 0.500] |
| k5-a-red | red | 0 | 0.50 | 12 | 12 | 12 | 12 | 12 | 0 | 12 | 0 | 0.500 | [1.000, 1.000] |
| k5-a-red | red | 1 | 0.50 | 12 | 12 | 12 | 12 | 11 | 1 | 11 | 1 | 0.417 | [0.917, 0.917] |
| k5-b-red | blue | 0 | 0.50 | 12 | 12 | 12 | 12 | 12 | 0 | 0 | 12 | 0.500 | [1.000, 1.000] |
| k5-b-red | blue | 1 | 0.50 | 12 | 12 | 12 | 12 | 10 | 2 | 2 | 10 | 0.333 | [0.833, 0.833] |
| k6-a-red | red | 0 | 0.60 | 12 | 12 | 12 | 12 | 12 | 0 | 12 | 0 | 0.400 | [1.000, 1.000] |
| k6-a-red | red | 1 | 0.60 | 12 | 12 | 12 | 12 | 12 | 0 | 12 | 0 | 0.400 | [1.000, 1.000] |
| k6-b-red | blue | 0 | 0.60 | 12 | 12 | 12 | 12 | 12 | 0 | 0 | 12 | 0.400 | [1.000, 1.000] |
| k6-b-red | blue | 1 | 0.60 | 12 | 12 | 12 | 12 | 12 | 0 | 0 | 12 | 0.400 | [1.000, 1.000] |

Binary TVD = |red frequency among valid responses − reference|. Bounds assign every unscorable response to either outcome; these are not confidence intervals. *Recorded attempts exclude missing and not_run rows; an error row does not prove service receipt. See summary.json for per-cell status/error counts.

## Temperature contrasts

| Cell | T low → high | Δ valid red | Δ valid TVD | Δ red bounds | Matched effective non-T options verified |
|---|---|---:|---:|---|---|
| k4-a-red | 0 → 1 | 0.083 | -0.083 | [0.083, 0.083] | unverified |
| k4-b-red | 0 → 1 | 0.500 | -0.300 | [0.500, 0.500] | unverified |
| k5-a-red | 0 → 1 | -0.083 | -0.083 | [-0.083, -0.083] | unverified |
| k5-b-red | 0 → 1 | -0.167 | -0.167 | [-0.167, -0.167] | unverified |
| k6-a-red | 0 → 1 | 0.000 | 0.000 | [0.000, 0.000] | unverified |
| k6-b-red | 0 → 1 | 0.000 | 0.000 | [0.000, 0.000] | unverified |

Matched by prompt/requested options, not by seed. Contrasts are omitted when available records disagree on backend or non-temperature settings. Lower TVD does not identify an internal cause or establish calibration.

## Replay and first-token probability

Replays with identical requested seed: 0/0 pairs with two valid responses and matching letter, out of 0 planned pairs. Replays are not new observations. Agreement does not prove determinism or verify seed enforcement.

Scores examined: 144. Exact with attested vocabulary: 0.
Top-k logprobs are not a full softmax. Report lower mass/bounds only when normalization and label IDs are attested. Unattested scores are not quantified. Even exact scores concern the first token of the attested distribution, not final-answer probabilities or simulated outcomes.

Sources: [CaliBench, §3.4.1 (scorability and TVD)](https://arxiv.org/html/2608.16829#S3.SS4.SSS1); [Ollama Generate API (top_logprobs)](https://docs.ollama.com/api/generate).
Descriptive analysis: no established IID assumption, significance test or equivalence conclusion.
