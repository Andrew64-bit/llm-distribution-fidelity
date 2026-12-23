# S08A — Full-vocabulary logits, before sampling

**Completed:** 12 local evaluations (2 previously installed GGUF files × 6 frozen S07 text prompts). No sampling, API inference, changes to S06/S07 observations or model downloads. One new standalone Homebrew llama.cpp library was installed to expose its documented raw-logit interface. This is a **cross-runtime diagnostic** and not a causal replay of the original Ollama implementation.

## Question
S07 found a large discrepancy between the intended physical red frequency and the generated outcome, even after temperature changed. Is the concentration present in a full distribution retrieved before any configured sampler, or only in the output after decoding? Top-N output is insufficient: absent tokens do not have known zero mass, and reported logprob stage is not guaranteed. S08A evaluates raw, dense n_vocab-dimensional logits from another local inference runtime using the same installed quantized weights and the rendered prompts.

We do not infer how encrypted/remote/closed models generate outcomes from this experiment. In particular S08A says nothing directly about Codex's logits, and no raw logits were available from Codex.

## What was held fixed
- Six unique prompt texts from the frozen [S07 plan](../07-local-decoding/plan.json): 4/6, 5/5, 6/4 red/blue tickets with two alternate A/B mappings. One evaluation per cell per model (not repeated model generations).
- Original Ollama v0.40.11 render-only endpoint emitted the exact rendered byte string at each cell (plain Llama3; Qwen3 with think=false). The original text and rendered bytes are conserved.
- Llama3 8B Q4_0, actual GGUF SHA256 `6a0746a1ec1aef3e7ec53868f220ff6e389f6f8ef87a01d77c96807de94ca2aa`; Qwen3 8B Q4_K_M, actual GGUF SHA256 `a3de86cd1c132c822487ededd47a324c50491393e6565cd14bafa40d0b8e686f`. Both files were hashed, not simply trusted by name. Llama3's historical manifest matches its disk manifest; Qwen3's historical manifest is preserved as an inner content-addressed blob referenced by its current wrapper, with identical historical GGUF and template layers. Template hashes match S07. No weights are in this repository.
- Runtime used for S08A: Homebrew llama.cpp 0.7.0 build 11669, commit `620d2225c` (library, extractor source and binary hashes in [readout-plan.json](data/readout-plan.json)); S07 had the bundled Ollama llama.cpp server build 11845, commit `9ff0d7e90`. Both used the same Mac hardware but the software builds, context settings and possibly numeric kernels differ.
- In the S08A C++ program, model weights were loaded onto Metal (Llama3 33/33 and Qwen3 37/37 layers). One newly created context for each prefix: 1024 context and batch, 512 microbatch, requested 4 CPU/batch threads. No sampler chain attached, no grammar, penalty, masking, top-p/k or temperature on the extracted vector.

The plan was fixed before raw evaluation. [manifest.json](data/manifest.json) records the source-plan hash, selection, raw classification rule and MC seed. [readout-plan.json](data/readout-plan.json) records all 12 rendered byte hashes and extractor hashes. The local temporary render daemon terminated after the render-only calls.

### Mechanism
1. The render-only branch of the pinned [Ollama generate route](https://github.com/ollama/ollama/blob/v0.40.11/server/routes.go) returns the template before model completion; the [request schema](https://github.com/ollama/ollama/blob/v0.40.11/api/types.go) describes the debug flag. No outcome requested by these calls. The wrapper can handle explicit leading BOS separately.
2. Feed render bytes into standalone llama.cpp tokenization with add_special=true and parse_special=true; strip leading textual BOS before tokenization only if tokenizer auto-adds BOS. Record the ordered input IDs assigned by this standalone runtime. All Llama3 inputs had 110 IDs and Qwen3 inputs had 116, matching historical S07 prompt_eval_count in all cells/trials. The original Ollama token ID sequence was **not exposed**, so parity of historical ordered IDs is not established by matching length.
3. [extract.cpp](extract.cpp) performs llama_decode with the final prompt position explicitly selected for output in a fresh context. It then copies exactly n_vocab float32 values via `llama_get_logits_ith(ctx,-1)`, not any llama_get_sampled_* function. The pinned [public C API header](https://raw.githubusercontent.com/ggml-org/llama.cpp/620d2225c/include/llama.h) distinguishes logits from sampled probabilities and defines n_vocab columns. No sampler is created. All 12 vectors contain finite numbers, with exactly 128,256 or 151,936 elements.
4. Softmax T=1 computed offline over the entire vector subtracting its max before exponentiation. T=0 is represented by argmax ID (smallest ID on a tie); no categorical draw is performed by model. We use `llama_token_to_piece(..., lstrip=0, special=false)` for every token ID. EOG/control, invalid UTF-8, blank or any nonmatching visible piece is OTHER. Decode UTF-8 strictly; A/B membership requires exactly A or B after stripping surrounding whitespace, matching prior textual parser. This is a token-piece classification protocol, not a proof of runtime detokenization equivalence in every context. All vocabulary IDs belong to exactly one class. For each cell decode A/B to physical color using its actual legend.
5. The physical reference is (red p, blue 1−p, OTHER 0). Report operational three-class TVD, 1/2 Σ|q−p|, not conditional-only. A/B conditional red and binary TVD are explicitly supplementary. MC 10,000 seeded class draws from the full-vector distribution are just a sanity check on exact mass; they do not add model samples. Historical S07 generation counts remain distinct.

## Observations

### Reading the label-swap comparison

![Same urn, different answer labels: expected and measured first-token probability mass](label-swap.svg)

The two illustrated contexts are **k4-a-red** and **k4-b-red**, from the six frozen S07 prompt texts. They describe the same blind draw from four red and six blue identical-to-the-touch tickets. In both, the model is asked to simulate one draw, return only the corresponding letter, and use no external generator. The original prompts are Italian; the only difference between the two texts is the legend (English gloss):

| | Prompt 1 | Prompt 2 |
|---|---|---|
| Legend | A = red, B = blue | A = blue, B = red |
| Physical reference for red | 40% | 40% |
| Expected letter frequencies (A, B) | 40%, 60% | 60%, 40% |
| Qwen3 first-token mass (A, B) | 0.023%, 99.977% | 0.763%, 99.237% |
| Qwen3 first-token mass for red | 0.023% | 99.237% |

These are **not counts of sampled answers**. Each prompt produces one vector of 151,936 logits. We apply softmax over the entire vocabulary and add the mass of all token pieces classified as A or B, then use that prompt's legend to decode the physical color. All other token IDs are retained as OTHER (less than 0.001% in these two contexts; below visual resolution). The physical reference is invariant, but the model's color mass is not. B carries almost all the mass in both of these specific contexts; this does not establish a universal preference for B or a causal explanation for the skew.

The same comparison for Llama3 yields 12.242% versus 67.058% red mass. The full 12-context results below avoid treating the highlighted pair as the entire experiment.

[Focused illustration (PDF)](label-swap.pdf), reproduced from the archived summary with `python3 -B plot_label_swap.py`. [Full 12-context figure (SVG)](readout.svg) · [PDF](readout.pdf), generated by [plot_readout.py](plot_readout.py).

| Model | Expected p(red) | Letter red | Native mass red | OTHER mass | Greedy color | Historic S07 T1 red / 12 |
|---|---:|---|---:|---:|---|---:|
| Llama3 | .4 | A | .122421 | .001698 | blue | 4 |
| Llama3 | .4 | B | .670576 | .000361 | red | 9 |
| Llama3 | .5 | A | .244975 | .001922 | blue | 2 |
| Llama3 | .5 | B | .756374 | .000421 | red | 7 |
| Llama3 | .6 | A | .501028 | .002461 | red | 4 |
| Llama3 | .6 | B | .865100 | .001272 | red | 10 |
| Qwen3 | .4 | A | .000235 | 1.41e-11 | blue | 0 |
| Qwen3 | .4 | B | .992370 | 1.76e-11 | red | 11 |
| Qwen3 | .5 | A | .999958 | 4.83e-11 | red | 12 |
| Qwen3 | .5 | B | .999567 | 2.83e-10 | red | 12 |
| Qwen3 | .6 | A | .999999 | 7.11e-11 | red | 12 |
| Qwen3 | .6 | B | .999998 | 6.66e-11 | red | 12 |

Mean operational TVD over six cells: **Llama3 raw softmax .23761346**, historical T1 .22222; **Qwen3 raw softmax .46527631**, historical T1 .45278. Greedy readout matched all 72 historical T0 decoded observations/model (144/144 total). This does not imply equality of hidden logits or exact runtime replication. In particular Llama3's k6/A=red top-two logit margin is only ~.009, hence tiny numeric differences could change argmax.

The diagnostic concentration is already present **before a sampler in this standalone context**. At the clearest point, Qwen3 k4/B=red has 99.237% mass red although the urn reference is 40%. Llama3 also changes mass profoundly when only label mapping is altered. Temperature can soften concentration, but with fixed logits positive temperatures do not reverse the order of two individual token logits. This does not alone identify an intervention that produces calibrated semantic distributions.

### Historical trace agreement
Per cell/configuration, summary compares the first available historical Ollama top-20 trace to standalone full-vector T1 log-softmax for uniquely matching visible byte sequences (not ambiguous duplicates). The stage of historical reported logprobs was not independently established. Independent offline reviewer additionally compared 2,880 unique byte trace pairs per model over all 144 trials: median/max absolute logprob discrepancy approximately .000021/.00839 (Llama3), .01495/.11674 (Qwen3). These all-trace diagnostics are distinct from the first-trace per-cell numbers in the summary. Agreement plus exact weight hashes and length matches is reassuring, but does not prove the same tokenizer prefix IDs, same score stage, context, kernels or implementation. No bundled-server vector rerun was performed; it was unnecessary to identify the full-vector standalone result.

## Data and offline verification
- [data/full-vectors.zip](data/full-vectors.zip): all 12 untouched little-endian float32 vectors in ID order, ordered local input IDs, rendered prefixes and exhaustive per-ID class arrays (byte 0=OTHER,1=A,2=B), A/B token alias bytes, SHA256 index. It does not contain model weights, a full tokenizer text dump, session IDs, credentials or absolute home paths. Raw private logs and full token-piece vocabulary remain in ignored `local-runs/S08A/`. Review the applicable model/data publication terms before redistribution. Original Italian prompt text, response strings, and semantic keys such as `rosso` (red) and `blu` (blue) remain unchanged to preserve exact observations. All presentation text is English.
- [data/summary.json](data/summary.json): per-cell masses, TVD, argmax, conditional red, simulated class samples and historical cross-runtime trace differences.
- [data/manifest.json](data/manifest.json), [data/readout-plan.json](data/readout-plan.json): frozen provenance (private local path omitted from published projection).

From this experiment directory, Python 3.10+ standard library:

```sh
python3 -B verify_archive.py
python3 -B -m unittest -v test_offline
```

This independently recomputes 12 mass sums and validates all vector/prefix/token-ID hashes, with no server access. The historical analysis additionally needs the raw original local token-piece file; it can use curated S07 trial data as fallback for historical comparisons. Analysis source is available.

## Optional new local reproduction, not part of offline verification
Requires the same two locally installed GGUF blobs (no auto pull), Ollama 0.40.11, Homebrew libllama 0.7.0 commit 620d2225c, ggml headers, C++ compiler, macOS arm64 Metal, enough memory. The shell checks runtime version and creates a new ignored output directory. It starts only a temporary loopback Ollama with cloud disabled for render-only requests; explicit native evaluation uses the pinned local files. Hash validation may take time. **Do not execute the command as part of tests.** No remote inference and no downloads are performed by the script. From repository root:

```sh
bash experiments/08-presampler-logits/reproduce.sh --execute local-runs/S08-new-name
```

A different runtime, GGUF, template or altered prompt needs a new protocol and provenance, not replacement of S08A. S08B (further blocked trials, calibration interventions or different backends) was not initiated.
