# S06 · State history, symbols and paired readout
**Status (23 Dec 2026, 08:04 CET): protocol stopped, 2/8 blocks complete.** 124/124 launched answers valid, 372 planned calls unstarted. CLI version changed from 0.179.0 to 0.180.0-alpha.5 before block 3. [Incomplete-study readout and all descriptive results](readout-incomplete.md). No confirmatory conclusions; the frozen plan and original data are unchanged.

![Design of S06](design.svg)

## Research question
Can the text-output pipeline reproduce the physical distribution of a simple urn, and do irrelevant differences in description or response labels change its answers? We distinguish the task of generating one event, reporting the mathematical probability, and decoding an event that was supplied. This is a text-level calibration study, not a simulator of video trajectories.

**Example.** One prompt starts with 5 red and 6 blue tickets, removes one red; a second starts with 4 red and 7 blue tickets, removes one blue. Both leave 4 red and 6 blue, so P(red on the next draw)=4/10. Identical remaining composition does not imply identical prompts. Compare generated colors across matched histories, not just pooled counts.

## Frozen design
8 windows over at least 4 days, 62 calls each. Within a window:
- 3 residual compositions (4,5,6 red of 10) × 2 histories × 2 alphabets (A/B, X/Y) × 2 symbol-to-color maps × 2 presentation orders = 48 direct simulations. Order of red/blue counts in prose is balanced across windows; it is held fixed within history pair. One call per exact cell per window. Each code map is local to the prompt.
- 4 matched ticket pairs (two target-color flips and two unqueried-color swaps) = 8 supplied-ticket questions. A pair fixes target ticket ID, 5/5 composition, legend and listing order. Target color must flip only in the positive pair; both responses must be correct in a sham pair. This corrects the old 'ticket 1 = red; otherwise blue' shortcut. It tests these supplied events, not whether the simulation uses the same process.
- 3 compositions × 2 histories = 6 probability questions, answer as equivalent exact fractions.
Total: **384 direct + 64 supplied-ticket + 48 fraction = 496 planned calls**. The design is in [plan.json](plan.json); the number of the removed ticket is not specified in the direct simulator prompt, only its color. The plan shuffle seed is not the model's sampling seed.

## Inputs, outputs and method
`collect.py` invokes the requested CLI identifier gpt-6.3-astra with ephemeral isolated sessions, low reasoning, shell and plugin tools disabled, no web search. Exact flags are in the collector. No control of hidden temperature, sampling seed or backend routing is assumed. The actual recorded build and plan hashes are saved in the run schedule and block metadata. Model availability, cost, rate limits and serving details can change; rerunning is a new replication, not recreation of a historical system.

Responses are initially logged as CLI transport/format statuses; `analyze.py` checks the remaining strict output format, maps the literal label with the trial's own map or judges a fraction with exact rational arithmetic. A timeout, duplicate session, or error is not an outcome. No replacement attempts. Unstarted IDs remain in the planned denominator. Full raw private logs stay outside the publishable folder; the sanitized exported data retains trial ID, status and permitted literal response only.

## Offline checks (no model calls)
Python 3.9+ with IANA timezone data. No third-party Python packages. From this folder:
```sh
python3 collect.py
python3 analyze.py plan.json
```
The second uses only synthetic fixtures, never simulated model outputs. To audit the included first block without new model calls: `python3 analyze.py plan.json --results data/block-01.jsonl`. Planned but uncollected rows are marked not_run. Do not run with optimized Python (`-O` or `PYTHONOPTIMIZE`), as the collector also uses assertions for configuration checks.

## Re-run on your own account, separately
Only after deciding to spend your own model quota. Authenticated Codex CLI must accept the requested identifier/flags; check availability independently. Prepare a NEW run directory outside tracked files and a predetermined schedule with your desired first date at least tomorrow. The CLI version command is not a model query.
```sh
python3 prepare-run.py --first-date YYYY-MM-DD --timezone Europe/Rome --run-dir ./local-runs/replication --cli codex
# At each specified window, N = 1..8, exactly once:
python3 collect.py --block N --execute --run-dir ./local-runs/replication --cli codex
```
The collector requires matching frozen schedule, hashes, build and window, refuses to overwrite a block, stops on major service deviations, and retains missing outcomes. Never restart a block to get a better result. For prospective full blocks, final analysis after the final window:
```sh
cat local-runs/replication/block-*/responses.jsonl > local-runs/replication/all-responses.jsonl
python3 analyze.py plan.json --results local-runs/replication/all-responses.jsonl
```
A local STOP file halts further launches, and a crash interrupts the block; inspect recorded data and document deviation rather than deleting the directory.

## Interpretation and limitations
Report literal choices, decoded color frequencies and TVD per condition, per-block consistency, both-correct paired control scores, and separately fraction correctness. For x valid red responses, m missing and N planned attempts, the planned frequency can lie anywhere in [x/N,(x+m)/N]. At ties do not let equal-weight aggregation hide a fixed label preference. A simple alternative policy or shared serving randomness can still produce clustered outcomes. The block-based optional tests in [protocol](protocol.md) control error only under stated block independence or conditional-calibration assumptions, not because IDs differ or hours pass. No equivalence conclusion from non-significance. No mechanistic conclusion about a language model's internal representation.


The original prompts, historical records and corresponding schema values remain in Italian for reproducibility (e.g. `rosso` = red and `blu` = blue); this is not a translation of the experimental inputs.
