# Stochastic fidelity in text-generating models
A small exploratory research project inspired by [CaliBench](https://arxiv.org/abs/2608.16829): does a language-model pipeline produce outcomes with the frequencies of a physical reference distribution? This is an independent, AI-assisted exploratory pilot.

## Why this repository exists
We separated probability statements from generated outcomes. Early trials exhibited strong concentration; switching labels exposed that a correct pooled proportion can hide collapse for each prompt. A later adversarial audit found that a supplied-ticket control could be passed by a trivial shortcut. S06 was designed as a prospective correction, not a retroactive change to historical data. It stopped before block 3 after a CLI version deviation; two completed blocks are retained as descriptive observations.

Read the [chronological research log](docs/research-log.md) for the motivations and corrections.

### Selected observations

- S01: 2,873 of 2,880 valid single-outcome die responses were 4 across 12 requested CLI identifiers and two languages. This does not identify a hidden sampling mechanism or prove independent trials.
- S05: a perfect pooled 50/50 tie concealed identical literal B outputs in all four tie cells. Controls exposed a shortcut; S06 repairs that control and reports the incomplete collection transparently.
- S08A: in two illustrative urn contexts with physical P(red)=0.4, Qwen3-8B Q4_K_M assigned red first-token mass 0.0002347 and 0.9923697 under two answer mappings. These are full-vocabulary softmax masses of standalone pre-sampler vectors, not empirical response frequencies or a causal diagnosis.
- S09: full first-token logits in six-way fair and loaded dice contexts show further representation sensitivity; 56 vectors, no new sampled outcomes.

![Same urn, different answer labels: expected and measured first-token probability mass](experiments/08-presampler-logits/label-swap.svg)

[All 12 contexts and method](experiments/08-presampler-logits/README.md#observations) · [Download figure (PDF)](experiments/08-presampler-logits/label-swap.pdf)

The [review](docs/review-2026-12-22.md) records limits and related literature. The [English experiment guide](docs/experiment-guide-S01-S08.pdf) is a dated explanatory snapshot predating S09 and the S06 stop; the current experiment pages govern status.


## Experiments
| Folder | Research question | Status |
|---|---|---|
| [01 · Fair die](experiments/01-fair-die/README.md) | Same outcome under repeated direct prompt? | Historical |
| [02 · Balanced urn](experiments/02-balanced-urn/README.md) | Does the next outcome change with the first draw? | Historical |
| [03 · Fair coin](experiments/03-fair-coin/README.md) | Face, printed symbol or presentation order? | Historical |
| [04 · Asymmetric urn](experiments/04-asymmetric-urn/README.md) | Pure alternation vs majority-compatible behavior? | Historical |
| [05 · Response curve](experiments/05-urn-response-curve/README.md) | Does concentration switch as the physical majority changes? | Historical; flawed control documented |
| [06 · State and label](experiments/06-state-and-label/README.md) | Matched histories, new symbols and corrected control | Interrupted: 2/8 blocks, 124 valid; 372 unstarted (23 Dec 2026) |
| [07 · Local decoding](experiments/07-local-decoding/README.md) | Temperature intervention on four fixed local checkpoints | Pilot and cross-family replication complete, 576 trials |
| [08 · Pre-sampler logits](experiments/08-presampler-logits/README.md) | Full first-token mass for urn prompts | 12 complete raw vectors |
| [09 · Six-way die logits](experiments/09-die-logits/README.md) | Does skew persist across six physical outcomes and rotated labels? | 56 complete raw vectors |

Each experiment has its own instructions, data or status, protocol, analysis and diagram. All explanatory content is provided in English. Original experimental inputs, prompts, returned outputs, archived protocol metadata, and historical identifiers retain their original bytes for reproducibility. Italian tokens in data denote e.g. `rosso` (red), `blu` (blue), `testa` (heads), and `croce` (tails); `diretto` is direct generation and `controllo` is a supplied-ticket control. Translated prompt excerpts in documentation are illustrations, not replacement prompts. Start at its README; offline analysis is not the same as a replication. New collection makes model-service requests and consumes quota; never assume a CLI identifier maps to distinct or stable weights. No model tests run automatically from the root. Historical records are sanitized projections, not full conversations. Preserve trial-level denominators; unscorable output is not an event.

## Shared scientific conventions
- Collectors request separate ephemeral CLI sessions for attempted trials; no guarantee of statistical independence. A latent value shared across sessions could induce highly correlated outcomes without changing individual marginal probabilities. That counterexample is not evidence it happened.
- Reference probabilities describe an ideal physical process specified in the prompt. Observed outcomes are strictly parsed and decoded with the trial's legend.
- TVD is one half the sum of absolute differences in probabilities; in binary outcomes, the absolute difference in one outcome's rates. Average per-cell error and error of pooled responses are distinct.
- New protocol, actual script/build/hashes and fixed denominators must be recorded before new collection. Not rejecting a hypothesis is not evidence of equivalence or calibration.
- No comparison to video world-model outputs or claim of novelty across the literature. See [Do LLMs Play Dice?](https://aclanthology.org/2025.coling-main.360/), [Lovering et al. (ACL 2025)](https://aclanthology.org/2025.acl-long.1417/), [Qiu et al. (EMNLP 2026)](https://aclanthology.org/2026.emnlp-main.1592/), [Jang et al. (Findings EMNLP 2026)](https://aclanthology.org/2026.findings-emnlp.2278/) and [PAWBench](https://arxiv.org/html/2608.27345v1#A4.SS1). These papers provide directly relevant prior art; this pilot illustrates related behavior under specified local and CLI configurations.

## Local use and reproducibility
Python 3.10+ recommended, no credentials stored. Review experiment-level dependencies and offline commands. Keep private raw service logs outside the publishable tree. The .gitignore excludes local run outputs, env files and caches; it is not a secret scanner. The repository includes sanitized experimental records and derived model outputs, prompts, metrics, and raw logit arrays; no private service-session IDs, account credentials, full conversation logs, or model weights are included. Review the applicable model/service terms for any new collection or redistribution. No open-source license has been selected; public visibility is not an implicit grant of reuse rights.


## Unified prospective backend runner

The shared runner is additive; it does not change the original historical experiments or the dedicated S06 collector. **No network, CLI subprocess or model request in the default dry-run**. Python 3.10+ and the local backend chosen by the user. Examples (dry-run only):

```sh
python3 runner.py --backend codex --model gpt-6.3-astra --plan experiments/01-fair-die/plans/baseline.json
python3 runner.py --backend ollama --model YOUR_LOCAL_TAG --plan experiments/07-local-decoding/plan.json --decoder-seed --allow-plan-options --one-token-diagnostic
python3 runner.py --backend api --model YOUR_API_MODEL --plan experiments/03-fair-coin/plan.json
python3 -m unittest discover -s tests -p 'test_*.py'
```

For a **new, explicitly authorized collection**, append `--execute --out local-runs/unique-name`. Never reuse an output directory. The API backend additionally requires `--allow-api`; optionally specify `--base-url` and `--api-key-env` (an environment variable name, not a credential value); any custom non-OpenAI host requires a separate explicitly designated credential variable rather than OPENAI_API_KEY. A remote API can incur metered costs. The Ollama adapter accepts loopback local service only; model installation/pulling is not part of the runner. Codex requires an already authenticated CLI. Do not equate any requested model name with stable underlying weights.

The runner normalizes historical plans into **new prospective trials** for one selected backend/model; these are not exact reconstructions of the service or historical stopping rule. Legacy S01 sweep gives 240 fixed attempts for the selected model (120 per language), not all twelve historical identifiers. S01 theory has 2 prompts. Other adapters preserve planned cell/task counts. The frozen S06 plan is refused unless `--replication-id NEW-ID` is given, which creates different IDs in a separate experiment and does not execute its historical eight-window schedule; use the dedicated S06 collector for that schedule. Do not use the unified engine to resume historical S06.

`--decoder-seed` is opt-in. The runner fixes trial seeds before execution; seeds in legacy/new plans are not implicit sampling controls. Explicit trial seeds must be unique except separately declared replay trials in the same normalized plan. S07’s separate optional replay file is design-only until reference-plan validation is implemented; do not execute it. One-token diagnostic collection additionally requires explicit --one-token-diagnostic and a one-token cap per trial without thinking. Backend-sent seed is not proof of deterministic execution, independence, or reproducibility. Configuration options explicitly carried by the plan require `--allow-plan-options`; API options may require `--supported-options temperature top_p seed` and must actually be supported by the endpoint. No unsupported sampling options are silently emulated. Codex cannot assert effect of temperature or seed. See the [API reference](https://platform.openai.com/docs/api-reference/chat/create) and [Ollama generate reference](https://docs.ollama.com/api/generate) for backend-specific semantics.

Outputs: `plan.json` (normalized trial IDs, prompts and provenance hash), `metadata.json` (requested settings, probe metadata), `trials.jsonl` (one planned record per attempted or skipped trial). Invalid format is separate from transport errors. Raw text from failed transports is omitted; invalid free text is normally omitted. The explicit local one-token diagnostic retains short completed text, including invalid tokens and exact whitespace, under the ignored private run directory for analysis. Review this raw trace before publication. Stop on quota, authentication, unsupported model or observed routing and record all remaining trials as not_run. No replacements. Time-separated blocks improve experimental design but do not by themselves establish independence. Keep live logs under the ignored `local-runs/` tree or outside the repo; manually review before publication.

For S07, see its own pre-specified protocol and results in [experiments/07-local-decoding/README.md](experiments/07-local-decoding/README.md). Difference in output behavior under interventions does not automatically identify model-internal probabilities, especially if decoding options, chosen tokenizer tokens or output constraints differ.
