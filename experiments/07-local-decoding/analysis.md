# S07 offline analysis

Canonical input: normalized frozen plan from the runner and corresponding trials.jsonl. Do not substitute S05 historical data. No backend calls or source edits; write summary.json, report.md and calibration.svg to a new directory.

```sh
# Offline tests and dry plan review
python3 -B experiments/07-local-decoding/test_analysis.py
python3 -B experiments/07-local-decoding/analyze.py --plan experiments/07-local-decoding/plan.json --out /tmp/new-s07-dry-analysis

# Only after authorized collection
python3 -B experiments/07-local-decoding/analyze.py --plan local-runs/S07/plan.json --results local-runs/S07/trials.jsonl --out local-runs/S07-analysis
```

For separate replay files, use --replay-plan and --replay-results. Missing IDs or changed prompts/settings/seeds are rejected. Replays are not new draws. Agreement concerns the accepted letter, not hidden bytes or proof of a deterministic decoder. Known incompatible runtime/model/options prevent comparison.

## Reporting

- Unit: logged request per prompt, crossing mapping, composition and temperature. Retain planned denominator, row counts, not_run/not_logged, recorded attempts, letter and color counts, validity. An error is not proof of service receipt.
- Conditional TVD uses valid outcomes only. Separately report worst-case bounds when every invalid/missing planned outcome is blue or red. Dots show valid frequencies; bars show missing-outcome bounds, not confidence intervals. No significance test or established IID premise. See [CaliBench §3.4.1](https://arxiv.org/html/2608.16829#S3.SS4.SSS1).
- Contrast fixed prompt/mapping and requested non-temperature settings, not paired seeds. Difference in red fraction and TVD, plus bounds on differences. Omit contrasts when recorded model/digest/runtime or non-temperature configuration differs. Requested settings are not verified effective settings.
- One-token cap and stop reasons affect validity. Do not reinterpret a length error as an outcome or assume the valid subset represents every attempt.
- Historical JSON retains the exact Italian prompts and semantic schema identifiers: rosso=red, blu=blue; p_target_rosso is reference red probability. Display reports translate these values only.

## Logprob diagnostic

[Ollama top_logprobs](https://docs.ollama.com/api/generate) is a list of likely tokens, not attested exhaustive vocabulary, whitespace variants or pre-sampling distribution. The adapter retains the trace and output position but does not verify token IDs, sampler stage or alignment with the first visible response token. Do not use the top-k list as full vocabulary mass or as an A/B distribution even when both letters appear.

Optional --scores sidecar.jsonl is reserved for an independent instrumented scorer, unavailable in the original protocol. Each row must have trial ID, scope=first_response_token, semantics=pre_sampler_softmax/post_sampler/unknown, normalized=true, exact_prefix_verified=true, label_token_sets_complete=true, verified disjoint label_token_ids for A/B, and tokens with unique token_id and finite natural logprob. exhaustive_vocabulary=true is a producer attestation, not inferred from top-k or both labels appearing. The analyzer additionally verifies normalization numerically. Do not assert unverified properties. conditional_rosso denotes the first-token red probability conditional on accepted A/B tokens in that specific scope.

For truncated normalized scores, let a and b be reported masses of accepted groups and r unreported mass. Accepted mass lies in [a+b, min(1,a+b+r)]; conditional A lies in [a/(a+b+r), (a+r)/(a+b+r)] when defined. These are conservative bounds without top-k renormalization. With verified exhaustive coherent lists, accepted mass is a+b and conditional A is a/(a+b), undefined when a+b=0. Neither identifies final valid response probability or benchmark output frequencies. Unknown semantics remain unknown even if residual mass is tiny.
