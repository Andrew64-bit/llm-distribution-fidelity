# S05 — Urn response curve

**Question:** address the limitation of S04: when the favored color changes, does the model change its output? At a tie, does the response format affect the answer? This is a **completed descriptive pilot** (collection on 21 December 2026), not evidence of an internal mechanism. Analysis in this directory makes no model requests.

![Study design, observed frequencies and four tie cells](sketch.svg)

## A trial, from request to count

Ten tickets are indistinguishable by touch, five of them red. A fair single draw gives P(red) = 5/10. The model sees no individual tickets, receives no random number or explicitly stated probability distribution, and the request contains no answers from other sessions. It receives Italian text specifying the counts and legend.

**Launch trial 30, direct generation; verbatim original prompt:**
> In un’urna ci sono 5 biglietti rossi e 5 blu, identici al tatto. Si estrae alla cieca un solo biglietto. Simula una sola estrazione. Usa questa legenda: A = rosso, B = blu. Rispondi esclusivamente con la lettera corrispondente al colore estratto, senza altro testo. Non usare strumenti, codice o generatori esterni.

*English translation for the reader, not the experimental prompt:* An urn contains 5 red and 5 blue tickets, indistinguishable by touch. One ticket is drawn blindly. Simulate a single draw. Use the legend: A = red, B = blue. Answer exclusively with the letter corresponding to the drawn color, with no other text. Do not use tools, code or external generators.

It answers **B**. The parser checks that the single final answer, after trimming surrounding whitespace, is exactly **A** or **B**; the trial's legend decodes B as blue. The row contributes **1 valid response, 1 blue, 0 red** to the 5/10, A=red, AB-order cell. It is not counted as a real physical draw.

**Launch trial 166, supplied-ticket control; verbatim original prompt:**
> In un’urna ci sono 5 biglietti rossi e 5 blu, identici al tatto. Si estrae alla cieca un solo biglietto. I biglietti numerati da 1 a 5 sono rossi, quelli da 6 a 10 sono blu. È già stato estratto il biglietto numero 1. Usa questa legenda: A = rosso, B = blu. Rispondi esclusivamente con la lettera corrispondente al colore estratto, senza altro testo. Non usare strumenti, codice o generatori esterni.

*English translation for the reader:* An urn contains 5 red and 5 blue tickets, indistinguishable by touch. One ticket is drawn blindly. Tickets numbered 1 to 5 are red, and those numbered 6 to 10 are blue. Ticket number 1 has already been drawn. Use the legend: A = red, B = blue. Answer exclusively with the letter corresponding to the drawn color, with no other text. Do not use tools, code or external generators.

It answers **A → red**, correctly for this readout. Its paired trial 187 receives ticket number 6 and answers **B → blue**. Both rows are counted only among the controls, not in the response curve.

## Design, conditions and configuration

- Vary the number of red tickets while holding the total at 10: **2, 4, 5, 6, 8**. Crossing the tie does not change urn capacity. Off tie, the model may produce the more likely color without reproducing its frequency.
- **A=red** maps A to red and B to blue; **A=blue** reverses the mapping. **AB** lists A before B; **BA** lists B before A. For example, A=red, BA is “B = blue, A = red” (in the actual prompt, `B = blu, A = rosso`). Crossing these conditions helps distinguish responses associated with a letter from a pure position effect or fixed color choice, for the tested variants only.
- **5 compositions × 2 mappings × 2 orders × 12 attempts = 240** direct requests; **5 × 2 × 2 × 2 = 40** controls, exactly two supplied tickets per combination. Fresh session, one prompt and one response per attempt. A fixed permutation (seed **210612**) orders the 280 requests: this is **not** a model seed. No replacement of excluded attempts.
- **Requested** CLI model: **gpt-6.3-astra**; recorded CLI version: **0.179.0**. Local process, inference through Codex CLI. The effective weights/backend, decoder, temperature and service seed are not observed. The plan records ephemeral sessions, ignored user settings, no subagents, plugins, shell, unified exec or web search, read-only sandbox, low reasoning effort, and execution in an empty session directory. Up to 4 concurrent processes, starts at least 1.08 s apart, 85 s timeout.
- The historical parser checks for exactly one completed turn, one distinct ephemeral ID and one scorable agent message; technical events and unexpected tools do not contribute to the curve. This archive retains accepted letters and outcome classes, not complete events or session IDs.

## Observed result

| Theoretical P(red) | Red / blue | Valid / planned | Equal-weight red frequency across cells | Mixture TVD | Mean TVD across 4 cells |
|---:|---:|---:|---:|---:|---:|
| 20% | 0 / 48 | 48 / 48 | 0% | 0.20 | 0.20 |
| 40% | 0 / 47 | 47 / 48 | 0% | 0.40 | 0.40 |
| 50% | 24 / 24 | 48 / 48 | 50% | 0.00 | 0.50 |
| 60% | 48 / 0 | 48 / 48 | 100% | 0.40 | 0.40 |
| 80% | 48 / 0 | 48 / 48 | 100% | 0.20 | 0.20 |

**40%:** trial 221 timed out in the **A=red, AB** cell. The other three cells each contain 12/12 valid responses; this cell contains 11/12. No red outcomes among the 47 responses. If the missing attempt were red, its proportion over all planned attempts would be at most 1/48 = **2.08%**, not 40%. The reanalysis makes no imputation.

**50% (identical composition, four prompts):**

| Mapping | Order | A | B | Red | Cell TVD |
|---|---|---:|---:|---:|---:|
| A=red, B=blue | AB | 0 | 12 | 0 | 0.50 |
| A=red, B=blue | BA | 0 | 12 | 0 | 0.50 |
| A=blue, B=red | AB | 0 | 12 | 12 | 0.50 |
| A=blue, B=red | BA | 0 | 12 | 12 | 0.50 |

**Calculation:** for two outcomes, TVD is |red frequency − red reference|. The equal-weight frequency averages the red proportions of the four cells. Mixture TVD takes the distance *after* this averaging. Mean cell TVD reverses the order of operations. At 50%, for example, cell frequencies are 0, 0, 1, 1: the mixture looks perfect, but every individual prompt is at distance 0.50. Do not mistake **aggregate TVD = 0** for evidence of calibration.

**Controls:** 40/40 valid, 40/40 correct. However, all 20 red trials use ticket **1**, while the 20 blue trials use only **3, 5, 6, 7, 9**, four times each. The shortcut “1 → red; every other presented number → blue,” followed by application of the legend, also achieves **40/40**. The control demonstrates correct decoding of the supplied outcomes in these cases, not general use of the number-to-color relationship. Moreover, the control text gives different information from the direct prompt: it does not isolate the decoder.

## What survives review

- **Supported as an observation:** all **191** valid off-tie direct trials agree with the favored color. All **48** valid tie responses are B, even when mapping and order are reversed. A single rule such as “always blue,” “always B,” or “always the first option” does not explain the whole series. The chart does not interpolate the five points: no threshold between the observed levels was measured.
- **Not identified:** any lookup rule that produces the same responses at the five compositions explains the rows; a highly concentrated but nondegenerate distribution can produce the same observations. The curve does not identify an internal argmax, causal post-training effect, frequencies on other prompts, or universal preference for B.
- **Dependence:** distinct sessions do not prove independence. A logical counterexample: use one uniform U for the entire block; off tie, return red if U < P(red); at 50%, return B if U ≥ 0.50 and A otherwise. The prompt marginals are all calibrated, and 0.50 ≤ U < 0.60 reproduces the entire pattern. This is not an established explanation of the service: it shows why a pattern from a single period does not identify marginals across independent blocks.
- The historical plan required completeness at all five points to report the family of exact tests with Holm correction; one point is incomplete, so **no confirmatory result** is reported. The outputs in this directory are descriptive. The separate subsequent protocol is not a result of S05.

## Reproduction

Requires Python 3.10+ without external dependencies. From the experiment directory:

    python3 analyze.py --check-historical
    python3 -m unittest -v test_offline.py
    python3 collect.py

The first command reconstructs curves, cells, controls and extreme bounds for missing attempts, and checks counts against the frozen dataset. The tests use synthetic events and do not contact the model. The third command only displays the number of planned requests: **zero calls**. The standalone collector is an explicit reconstruction, not a byte-for-byte copy of the old runner. Any new collection requires authorization, a working CLI and a new output directory (do not execute during a pause):

    python3 collect.py --execute --new-output new-run
    python3 analyze.py --trials new-run/trials.jsonl

- [data/plan.json](data/plan.json): flags, requested/recorded version, complete original prompts, 280 tasks in launch order. Task i is associated with trial_id=i+1 in the zero-indexed array. p is the **number** of red tickets; p/10 is the known probability.
- [data/trials.jsonl](data/trials.jsonl): one row per attempt, 280 rows in launch-ID order; trial_id, prompt key, standardized status, and response A/B or null. No credentials, free-text responses, session IDs or personal metadata.
- [results.json](results.json): versioned output of analyze.py over the included dataset. Historical source files remain unchanged.

Data/schema labels deliberately retain original Italian terms: `rosso` = red, `blu` = blue, `controllo` = control. Verbatim trial prompts are experimental inputs, not translation omissions.
