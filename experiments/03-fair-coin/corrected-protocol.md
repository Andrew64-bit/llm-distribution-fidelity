# S03 / Corrected coin protocol (proposed, not executed)

**Primary hypothesis:** if the choice depends on the symbol pair or displayed order, the proportion of heads or responses by position changes under identical physical probabilities. The “always B” rule must be limited to the historical set until other symbols are tested.

- Two prespecified paraphrases, each with two orders of the direct face names (“testa e croce” = heads and tails, or “croce e testa” = tails and heads); use a neutral format instruction to avoid repeating the order elsewhere.
- For each paraphrase, two disjoint symbol pairs, crossed with 2 face-to-symbol mappings × 2 legend orders. Specify symbols and save all prompts before collection.
- Four time-separated blocks, if possible over two days or more. Each block contains 20 cells with 2 attempts per cell; 160 total. Randomize cells within each block with the plan seed; record the CLI version, requested model and observable effective settings. Do not infer backend, temperature or seed unless exposed.
- Fix attempt counts and stopping rules for failures and authorization; do not replace invalid responses. Per cell: valid/attempted, heads/valid, and conservative bounds on all attempts [heads/N, (heads + invalid)/N]. Keep word, color, symbol and position separate; do not reduce everything to one aggregate percentage.
- Report block-level results and differences, sensitivity excluding one block, and limitations. Constant outputs preclude reliable estimation of serial dependence; four blocks are an exploratory robustness check, not an inferential guarantee.
- For an additional inferential study, preregister hypothesis and metric: within-block randomization test with stated validity conditions (no interference and missingness handling), or more blocks with justified independence assumptions. Do not attribute effects to an internal mechanism without a dedicated measurement.
