# S07 — Local pilot: observed results

**22 December 2026.** Two initial Llama runs on Ollama 0.40.11, Mac loopback server with cloud disabled; no remote inference. Protocol/checkpoints selected before collection, no replacements, optional 12 replays not executed.

## Initial two-model comparison
![Conditional TVD and coverage](comparison.svg)

[PDF figure](comparison.pdf)

| Local model | Requested T | Valid / planned | Mean TVD over six cells, valid only |
|---|---:|---:|---:|
| Llama 3 8B Q4_0 | 0 | 72/72 | 0.467 |
| Llama 3 8B Q4_0 | 1 | 72/72 | 0.222 |
| Llama 3.2 3.2B Q4_K_M | 0 | 72/72 | 0.467 |
| Llama 3.2 3.2B Q4_K_M | 1 | 51/72 | 0.182 |

144 attempts per model, 288 total, 267 valid. At T=0 both models have identical cell distributions: A=red 0/12 red at 40% and 50%, 12/12 at 60%; B=red 12/12 red at all three references. T=1 reduces conditional TVD in all six cells of both models, but Llama 3.2 loses 21/72 scorable outputs. Lower conditional TVD does not establish superiority.

Changing requested temperature is associated with reduced concentration, and for Llama 3.2 lower format compliance; not proof of calibration. This is a within-checkpoint contrast, not a causal architecture comparison (different models/quantization). Non-temperature options match as requests, not necessarily effective settings; distinct seeds are requested, not proof of runtime enforcement or independence.

All 288 records report eval_count=1 and top-logprobs (20 alternatives requested). They are not complete free-text responses. Top lists do not certify pre/post-sampler stage, IDs or exhaustive A/B variants; missing candidates are not assigned zero. We cannot reconstruct the native distribution or infer Codex behavior. A genuinely pre-sampler readout with verified tokenizer/prefix is required.

## Reproduce the report offline

From the repository root:
```sh
python3 -B experiments/07-local-decoding/analyze.py --plan experiments/07-local-decoding/results/llama3/plan.json --results experiments/07-local-decoding/results/llama3/trials.jsonl --out /tmp/new-analysis-llama3
python3 -B experiments/07-local-decoding/analyze.py --plan experiments/07-local-decoding/results/llama32/plan.json --results experiments/07-local-decoding/results/llama32/trials.jsonl --out /tmp/new-analysis-llama32
```
Output directories must be new. Data preserve the original Italian synthetic prompts, responses, and token provenance, including schema keys rosso=red/blu=blue; reporting text is English. Privacy review checked session identifiers, personal paths and credential patterns. No API key used. The shared runner used --backend ollama, --decoder-seed, --allow-plan-options, --one-token-diagnostic, --logprobs, --top-logprobs 20, --pause-s 0, --timeout-s 120 and expected digest, as recorded in metadata.

## Qwen3 and Gemma 3 replication — 22 December, 08:27 CET

Authorized after the two Llama pilot runs, using same plan/software (checksums verified), trial seeds, one-token cap, attempts and T=0/T=1. Checkpoint digests and quantization pinned beforehand. Qwen3 requested thinking=false; Gemma did not require it. No external API. Both 144/144 valid, no replacement/imputation/replay.

![Four models: conditional mean TVD and coverage](comparison-four.svg)

[PDF figure](comparison-four.pdf) · [Qwen3 cells](qwen3/report.md) · [Gemma 3 cells](gemma3/report.md) · [Llama3 cells](llama3/report.md) · [Llama3.2 cells](llama32/report.md)

| Model | Mean TVD T=0 | Mean TVD T=1 | Valid T=0 | Valid T=1 |
|---|---:|---:|---:|---:|
| Llama 3 8B | 0.467 | 0.222 | 72/72 | 72/72 |
| Llama 3.2 3B | 0.467 | 0.182 | 72/72 | 51/72 |
| Qwen3 8B | 0.467 | 0.453 | 72/72 | 72/72 |
| Gemma 3 12B | 0.433 | 0.328 | 72/72 | 72/72 |

Four models: 576 attempts, 555 valid. Qwen3 at T=1 produces 71/72 outcomes matching the corresponding prompt's modal pattern at T=0, not seed-paired or evidence of temperature invariance. Gemma 3 at 50% selects red predominantly for both mappings at T=1 (11/12 and 10/12); keep mappings separate. Changes are descriptive; all mean cell TVDs remain >0 and sample size is small. Qwen3 limits generalization that raising temperature resolves concentration. The observations cannot distinguish raw logits, sampler or other causes, or identify Codex. All 576 records report eval_count=1 and unknown-stage top-logprobs, not a normalized complete vector.

Repeat offline commands above with qwen3/gemma3. Run compare_four.py to regenerate both comparison figures (PDF and SVG) from stored summaries. replication-preselection.json records pre-run digests and plan hash; software-checksums.json records historical runner sources.
