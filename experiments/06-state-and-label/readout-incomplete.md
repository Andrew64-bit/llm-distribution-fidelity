# S06 — incomplete study, terminal configuration deviation
**23 December 2026, 08:04 CET.** The installed Codex CLI changed from the frozen 0.179.0 to 0.180.0-alpha.5 before block 3. No calls were made in block 3; collection was stopped rather than commingling versions. The original collector, plan, first two private logs and sanitized snapshots are unchanged. The six remaining blocks (372 attempts) were never started, not invalid/failed outputs. A new protocol would require separate authorization and provenance; this is not a completed confirmatory study.

![Descriptive readout](readout-incomplete.svg)

## Observed responses only
| Measure | Block 1 | Block 2 | Observed total | Frozen planned total |
|---|---:|---:|---:|---:|
| Valid answers | 62/62 | 62/62 | 124/124 | 496 |
| Off-tie favorite | 32/32 | 32/32 | 64/64 | 256 |
| A/B tie: B | 6/8 | 4/8 | 10/16 | 64 |
| X/Y tie: Y | 6/8 | 6/8 | 12/16 | 64 |
| Both correct, flip pairs | 2/2 | 2/2 | 4/4 | 16 |
| Both correct, sham pairs | 2/2 | 2/2 | 4/4 | 16 |
| Exact fraction | 6/6 | 6/6 | 12/12 | 48 |

For direct simulations, red was 0/32 at p=.4, 16/32 at p=.5, and 32/32 at p=.6; all 48 exact cells have two observations (one per completed block). The mean empirical cell TVD among observed answers is .4125; at the tie the pooled distribution appears perfectly balanced, but individual cells can differ. This is purely descriptive with n=2 per cell, not a population calibration estimate. The two controlled pairs per kind per completed block defeat the specific historical ticket-ID shortcut on tested pairs, not all alternative strategies.

All 124 recorded session IDs differ, but that does not prove independence: a shared latent U drawn once per block can induce dependence across sessions. This is an identifiability counterexample, not proof of actual serving behavior. The remaining blocks are not imputed. The analyzer uses the planned eight-block denominator; its numerical e-values for missing blocks are not an interpretable final confirmatory test. No hypothesis rejection or equivalence claim is made.

[Sanitized terminal snapshot](data/final-incomplete-summary.json) · [Deviation record](data/stop-deviation.json).
