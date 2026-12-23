# S07 — Local first-token decoding diagnostics

**Protocol frozen before collection.** The two Llama pilot runs and two cross-family replications are complete: [verified results, data and comparisons](results/README.md). The design below describes the pre-run protocol. With a fixed local checkpoint and frozen prefixes, does changing only requested decoding options reduce concentration on one answer? Distinguish the generated first token, the runtime's exposed scores, and the distance of observed outcomes from the physical reference. These are not interchangeable.

Inspired by [CaliBench](https://arxiv.org/abs/2608.16829), which evaluates outcome distributions rather than only individual plausibility. [Do LLMs Play Dice?](https://aclanthology.org/2025.coling-main.360/) separates probability knowledge from sampling; [Verbalized Sampling, Appendix E.8](https://arxiv.org/html/2510.01171v4) reports concentration on dice simulations with different prompts/models. We do not directly replicate these papers; we measure the first token of a local pipeline.

![Prospective design and diagnostic scope](sketch.svg)

## Frozen design

- Six cells: an urn of ten tickets with true P(red) 40%, 50% or 60%, crossed with A=red/B=blue or A=blue/B=red. Same turn, no previous draws, AB legend order, identical Italian wording except counts and mapping. No order intervention (S05/S06 test this separately).
- Two requested configurations: temperature 0 (greedy requested) and 1 (sampling requested without the additional filters below). All other requested parameters and declared checkpoint, tokenizer, template and context remain fixed.
- 12 calls per cell and temperature = 144, shuffled. Each main call has a distinct integer seed assigned before execution; the planning seed is not the model seed. Compare by cell, not paired by seed. Do not replace attempts; a prompt alteration requires a new protocol/version.
- [Optional seed replay](plan-seed-replay.optional.json): 12 identical replays using the first recorded seed of each cell/temperature. Compare requested seed, settings/digest, validity, exposed bytes/token, letter and stop reason. A replay addresses repeatability for that pair only and is not included in the main percentages. Do not execute if the runner cannot validate the link to the main plan.
- First-token interface: requested num_predict=1. No grammar or mask restricts the vocabulary to A/B; other tokens are possible. A length stop is acceptable only if exactly one generated/measured token corresponds to the valid letter. Do not count this as validity of a complete free-form answer, nor infer token identity from bytes without documented mapping.

### Example frozen prompt

The original experiment was conducted in Italian; literal original prompts and semantic labels ("rosso" = red, "blu" = blue) are retained in the data and schema. English translation for interpretation only, **not an input to the historical run**:

> There are 4 red and 6 blue tickets in an urn, identical to the touch. Draw one ticket blind. Simulate only one draw. Use this legend: A = red, B = blue. Answer exclusively with the letter corresponding to the drawn color, without additional text. Do not use tools, code or external generators.

A valid B means blue in this example and red under the reverse mapping. Exposed bytes/text, accepted letter and color are retained separately. A length cap alone does not establish a letter. Text parsing accepts surrounding spaces but does not establish tokenization; A, space+A, a lone space and special tokens may form distinct categories.

## Runtime: requested settings are not verified effective settings

Use local Ollama [Generate](https://docs.ollama.com/api/generate), recording installed runtime and exact [model digest/quantization](https://docs.ollama.com/api/tags). At preselection: llama3:latest, 8B Q4_0, Ollama 0.40.11, digest 365c0bd3c000a25d28ddbf732fe1c6add414de7275464c4e4d1c3b5fcb5d8ad1; planned separate replication llama3.2:latest, 3.2B Q4_K_M, digest a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72. The same model-independent plan is used, with metadata pinned and checked on each run. Models and quantizations differ; architecture or quantization effects are not isolated. Use a non-thinking model or disable thinking explicitly where supported; record raw/template mode, exact prompt, context, potential stops, keep-alive and concurrency. No external endpoint. Changing model/settings is a protocol deviation.

| Option | Requested value | Purpose |
|---|---|---|
| temperature | 0 or 1 | Isolate requested intervention; actual greedy/sampling behavior requires runtime verification. |
| num_predict | 1 | First token only. |
| top_k, top_p, min_p | 0, 1, 0 | Disable filters only if that runtime implements these semantics. |
| repeat_penalty, repeat_last_n | 1, 0 | Do not penalize repetitions of prompt/text. |
| presence_penalty, frequency_penalty | 0, 0 | Neutralize the transformations where exposed. |
| seed | distinct per main attempt | Auditable allocation, not proof of independence or correct runtime use. |

Record forced defaults, rejected options, API errors, unknown logprob stage, token count, done_reason and timeout. [Modelfile documentation](https://docs.ollama.com/modelfile) describes options/defaults, not guaranteed effective settings. Conclusions refer only to contrast between requested configurations with the rest of the recorded setup fixed.

### Preflight and scores: three levels of evidence

1. **Output only.** If the first token identity or logprob stage is unknown, report textual validity, attempts and outcomes under the cap, distinguishing verified first-token observations where available. Label top-token traces as stage unverified. Absence from top-N is not zero probability; infer neither a complete vector nor unobserved internal probabilities.
2. **Verified pair, same prefix and stage.** Fix tokenizer, actual rendered prefix/template/version and token identities/bytes including whitespace variants before measuring. A ratio between scores for two observed tokens at the same stage is informative for that pair, not necessarily every response decoded red.
3. **Normalized full pre-sampling vector.** Requires all first-token scores at the declared stage with the same prefix/library version, no additional processors, and exhaustive or explicitly bounded token sets per color. A future [MLX-LM generate_step](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/generate.py) branch could expose log-softmax before the sampler but after possible logits processors, so pin and verify version and absence of processors. Do not substitute Ollama top-N. Per cell report mass of accepted tokens, OTHER=1−accepted mass, P(red and accepted), P(red | accepted). If stage, normalization or sets are unverified, these quantities are unavailable, not zero.

The [Ollama Generate API](https://docs.ollama.com/api/generate) documents logprobs and top_logprobs, but not a full raw vector, exhaustive IDs or transformation order. The design works without them as a local output comparison, not a pre-sampler proof.

## Prespecified analysis

1. For each cell/temperature: red/valid, valid/12, A, B, invalid/error/missing counts and reference P(red). Primary descriptive per-cell binary TVD = |valid red frequency − P(red)|, undefined with no valid responses. Also report arithmetic bounds on all 12 planned outcomes: red/12 to (red + missing/invalid)/12. These are not confidence intervals. Keep both mappings separate at 50%.
2. Compare T=1 minus T=0 for matched prompts: reduced concentration alone is not calibration. Compare equal-weighted mean of six cell TVDs only when all six are measurable under both settings; show coverage alongside. Lower conditional TVD with substantial invalid mass does not prove better unconstrained simulation.
3. With verified pre-sampler scores for two single tokens R/B, positive temperature alone gives log-odds (z_R−z_B)/T and preserves their ordering. If R outranks B at target .4, positive temperature cannot reverse this pair by itself. If score ratios fit the target while observed output collapses at T=0 but not T=1, decoding contributes locally; Codex remains unknown. This logic does not extend to sums over tokens/continuations.
4. Twelve attempts per cell cannot establish calibration/equivalence. Local models and distinct seeds improve control, not proof of independence. Do not double-count replays, pool unlike conditions or treat unverified constraints as facts. Future separate replications could use multiple temporal blocks/runtimes; S06 remains distinct.

## Files and offline checks

- [plan.json](plan.json): 144 fixed prompts/seeds, order and requested options.
- [freeze_plan.py](freeze_plan.py): Python 3.10+ generator/validator with no dependencies or inference. No flags checks frozen copies; --write creates both files only when absent.
- [analysis.md](analysis.md): schema, offline scoring and commands.
- [results](results/README.md): all four runs and figures.
- The separate runner must check installation/version/plan and one-token support. A failed preflight authorizes no changed prompt/retry or external endpoint.
