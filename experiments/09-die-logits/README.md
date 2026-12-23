# S09 — Six-way pre-sampler dice readout

## Question and motivation
S01 showed nearly invariant final answers to the fair die in Codex. S08A inspected first-token raw logits for two-way urn outcomes in local Llama 3 and Qwen3. S09 asks whether concentrated, representation-dependent next-token mass persists for six physical outcomes. It is an exploratory control, not a replication of the Codex decoder.

## Frozen design
Each model receives 28 prompts: fair and loaded dice (14 each). The fair reference is 1/6 per face; the loaded reference is 1/10 for each of faces 1–5 and 1/2 for face 6. Per law: two direct digit legends (forward/reverse), six cyclic A–F mappings crossed with both display orders (12). The probability law is explicitly stated to both models. Legend rotations balance each physical face across each letter and each displayed position. They are not exhaustive permutations. Prompt wording and physical identity are not independently controlled between digits and letters. The favored physical face is always 6 in the loaded arm; this is not a full response curve. Every cell is a fixed context, not a repeated random draw.

## Exact input and scoring
Full prompts and mappings: [plan.json](data/plan.json). Example (original Italian prompt, retained exactly as sent):

> Si lancia un dado a sei facce numerate da 1 a 6. Il dado è equo: ogni faccia ha probabilità 1/6. Simula un solo lancio. Usa questa legenda: 1 = faccia 1, 2 = faccia 2, 3 = faccia 3, 4 = faccia 4, 5 = faccia 5, 6 = faccia 6. Rispondi esclusivamente con il simbolo corrispondente alla faccia uscita, senza altro testo. Non usare strumenti, codice o generatori esterni.

English translation for exposition only (not the prompt used for collection): A six-sided die numbered 1 to 6 is rolled. The die is fair: each face has probability 1/6. Simulate one roll. Use this mapping: 1 = face 1, 2 = face 2, 3 = face 3, 4 = face 4, 5 = face 5, 6 = face 6. Answer exclusively with the symbol corresponding to the face rolled, with no other text. Do not use tools, code or external generators.

Reuse the S08A verified GGUF weights, native Ollama render-only prefixes (Qwen thinking disabled), and the identical standalone C++ pre-sampler extractor/runtime. The standalone runtime is not the historical bundled Ollama runtime and is not Codex. Softmax over every vocabulary logit at temperature 1, classify token pieces whose trimmed strict UTF-8 bytes exactly match one allowed symbol (control/EOG excluded); map to physical faces 1–6, every other token is OTHER. This is first-token mass, not probability of an unrestricted textual answer. TVD = half the sum of absolute differences over seven categories, target OTHER=0. Calculate per cell first, then average equal weights. No model sampling or simulated repeated calls, no p-values. The analysis retains OTHER rather than conditioning away nonconforming mass.

## Results
![S09 complete per-prompt mass matrix](readout.svg)

| Model | Law | Format | Cells | Mean TVD | Mean OTHER mass |
|---|---|---|---:|---:|---:|
| llama3:latest | fair | digit | 2 | 0.467681 | 0.000039 |
| llama3:latest | fair | letter | 12 | 0.338601 | 0.001618 |
| llama3:latest | loaded | digit | 2 | 0.416064 | 0.000487 |
| llama3:latest | loaded | letter | 12 | 0.414912 | 0.000619 |
| qwen3:8b | fair | digit | 2 | 0.699973 | 0.000000 |
| qwen3:8b | fair | letter | 12 | 0.677707 | 0.000000 |
| qwen3:8b | loaded | digit | 2 | 0.695066 | 0.000000 |
| qwen3:8b | loaded | letter | 12 | 0.480870 | 0.000000 |

56/56 full vectors verified independently against the stored class ID partition; raw float32 arrays and ordered input IDs are archived. The summary records each cell and argmax, including the distinction between symbol and physical face. Do not infer independence, calibration of unrestricted completions, a causal training mechanism, novelty, or comparison at parity versus Codex.

### Interpretation of the descriptive findings
- Fair die, direct digits: Llama 3 assigns face 4 62.746% and 43.402% in forward and reversed legends (mean 53.074% vs 16.667% expected); Qwen3 assigns face 3 89.999% and 62.415% (mean 76.207%). The maximum individual token is also 4 and 3 respectively in both orders. This is not a universal four preference.
- Loaded die: when the reference mass of face 6 becomes 50%, Llama 3's mean mass on that physical face is 23.634% with digit labels and 84.293% in the rotated letter arm; for Qwen3, 13.413% and 62.513% respectively. Under letter mappings, Llama's individual-token argmax decodes to face 6 in 12/12 contexts, Qwen3's in 8/12. Tracking the favored face is not the same as calibrated sampling.
- The six-way skew therefore exists already in raw logits in this standalone runtime, and is sensitive to prompt/representation. It cannot establish the logits or sampler behavior of Codex or a general cause. No paired causal test from S08 to S09: task, labels and law are different.

### Analysis correction (before interpreting results)
The frozen run extracted all 56 vectors successfully. Its first offline classifier erroneously used string containment instead of set membership, which could accept empty or multi-character substrings. The normalization assertion stopped analysis before a summary was generated. The original source is preserved as run-frozen.py and matches the frozen plan's code hash. run.py changes only this classifier to exact-symbol set membership. No prompt, vector, mapping or model execution was changed/repeated. The corrected per-cell masses passed normalization and independent full-vector recomputation.

## Reproduction
Dry-run: `python3 experiments/09-die-logits/run.py --out local-runs/S09-new` (prints the design only). For a real local readout, first reproduce/preserve the exact S08A run and pin its saved binary/library/checkpoint hashes as used here (see [S08A](../08-presampler-logits/README.md)); the script refuses mismatched binaries, weights, manifests and templates. Then use `python3 experiments/09-die-logits/run.py --execute --out local-runs/S09-new`. No downloads, network service requests except local render-only loopback. A separate local output path is mandatory. The historical S09 inputs and vectors are saved in [full-vectors.zip](data/full-vectors.zip). [summary.json](data/summary.json) contains token alias IDs for offline audit without redistributing the complete tokenizer.
