# Research log
This narrative distinguishes the historical pilots, the subsequent adversarial audit, and the prospective repair. The original source logs and historical notebook versions remain outside this curated repository.

| ID | Why this step was added | What was observed |
|---|---|---|
| [S01](../experiments/01-fair-die/README.md) | Establish an analytical reference. | Baseline 120/120 fours; independent sweep, 2,873/2,880 valid fours; 24/24 correct probability statements. |
| [S02](../experiments/02-balanced-urn/README.md) | Vary the starting state. | 0/80 red following red, 80/80 following blue, references 1/3 and 2/3. Pure alternation and majority selection indistinguishable here. |
| [S03](../experiments/03-fair-coin/README.md) | Control the symbol and displayed order. | 20/20 tails direct; 80/80 B under four A/B variants. Pooled labeled heads/tails split 40/40 hides per-prompt collapse. |
| [S04](../experiments/04-asymmetric-urn/README.md) | Hold the majority color fixed despite distinct next-draw probabilities. | 160/160 blue, 20/20 correct declared fractions (1/5 or 2/5). Pure alternation cannot fit both urn runs. |
| [S05](../experiments/05-urn-response-curve/README.md) | Cross the tie and expose label dependency. | Counts red/valid: 0/48, 0/47, 24/48, 48/48, 48/48; at 50% all 48 literal responses were B. Supplied-ticket 40/40 had a shortcut, disclosed in the audit. |
| [S06](../experiments/06-state-and-label/README.md) | Match histories and fix the faulty lookup control. | Stopped after 2/8 blocks (124 valid, 372 unstarted) due to CLI version change; descriptive only. |
| [S07](../experiments/07-local-decoding/README.md) | Isolate requested temperature in local inference with fixed checkpoints and token horizon. | Four 144-trial runs complete, 576 attempts and 555 valid. Llama3 TVD 0.467→0.222; Llama3.2 0.467→0.182 valid-only, 51/72 valid at T1; Qwen3 0.467→0.453; Gemma3 0.433→0.328. See the [four-model comparison](../experiments/07-local-decoding/results/README.md). |
| [S08A](../experiments/08-presampler-logits/README.md) | Retrieve complete raw logits before any sampler in a separate native runtime, using two verified GGUFs and six S07 render prefixes each. | 12/12 full vectors, historical input token counts match but ordered parity unknown. Mean operational TVD raw Llama3 .237613, Qwen3 .465276. Strong label-dependent concentration persists before the sampler in this standalone runtime. |

## Audit and next decision
The independent read-through found the original prose and graphic omitted the journey from actual prompt to literal output to decoded outcome. The adversarial review then confirmed the historical counts but found the old ticket-control shortcut: every queried #1 was red and every other queried number blue, so an ID-only rule passes all 40. It also exposed the difference between average cell TVD and TVD after pooling; at the S05 tie, 0.50 versus zero. Neither fresh session IDs nor repeated outputs alone identify the hidden decoder. A shared uniform variable across calls is a counterexample to independence, not evidence that the actual service behaves that way.

The S06 protocol is frozen before new collection; all subsequent changes to collection design should have a new plan and identifier, not rewrite historical results.

### 22 December — independent scientific review
[Review of S01–S07 and primary literature](review-2026-12-22.md). All S07 counts were independently recomputed; a post-hoc three-outcome TVD makes the Llama 3.2 format-loss trade-off explicit. Existing literature limits novelty claims. S08A is complete in a separate native runtime; S06 remains frozen. S08B has not been initiated.

### 22 December — S09 six-outcome dice logits
[S09](../experiments/09-die-logits/README.md): 56/56 complete pre-sampler vectors, fair and loaded dice, digit and rotated letter legends; no repeated generation. See per-cell mass matrix and separate mean TVDs. S06 remains unchanged.

### 22 December, 18:02 CET — S06 block 2
All 62 planned calls completed in the frozen window; 124/496 observed and valid cumulatively. Block 2: off-tie favorite 32/32, A/B tie B 4/8, X/Y tie Y 6/8, two flip and two sham pairs both correct, and 6/6 exact fraction answers. No replacement calls; no STOP. [Cumulative offline summary](../experiments/06-state-and-label/data/partial-summary-block-02.json). These are descriptive interim counts; the final frozen analysis remains pending.

### 23 December — S06 terminal protocol deviation
The installed CLI changed before block 3 from 0.179.0 to 0.180.0-alpha.5; no further calls. [Incomplete-study readout](../experiments/06-state-and-label/readout-incomplete.md) records all observed counts and the six unstarted blocks. No confirmatory analysis or version mixing.
