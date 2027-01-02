# From probes to routes

Each action has 117649 inputs. One design tests all six outputs simultaneously. Candidate families are fixed. Dependencies, conditions and reverse operations are chosen per world. Seven independent augmented samples fit an affine expression modulo 7. Challenge it through 14 samples, expanding to 51 on failure. Random column relabelings of u+i·v produce 49 rows covering every pair of values in every column pair. Add a diagonal and an independent challenge. Every coordinate pair can interpolate all 49 rows, so test quadratic, grouped and piecewise rules first. Resolve remaining ambiguous tables during tasks.

For public world 2, action 0, all inputs at 5 gave 4 against a predicted first value of 3. The replacement used x0 × x5 while the third output retained x0 + x2. In world 3 the same challenge gave 5 against 0. Grouping by x3 revealed a first-coordinate increment of 2 when x3 < 3 and a copy of the final input otherwise. Use `explain` to inspect.

Fit invertible affine operations with arguments reversed. For local changes, enumerate dependencies and preserve every preimage. Invert global unary permutations row by row. Backward search from the target meets five forward layers after up to five reverse layers. Missing inverses trigger forward beam search and unknown operations use real queries. Replay before submission. Rare conditions or high-order effects can defeat the approximation. A failed replay does not trigger a full refit.

## Experiment

Run `nice -n 10 python3 -B experiment.py`. Columns in `results.txt` give world, mode, solves, total queries including discovery, snapshot bytes and group CPU seconds. Breadth first solved 1, 0, 1 and 12 across four public worlds. Matched and cold memory each solved all 96 with 1244 and 16194 queries. Cold starts relearn per task. Both also passed all five in-house worlds. Removing inverse relations alone left worlds 1, 2 and 6 at 24 each. World 5 dropped from 24 to 12 and CPU rose from 0.0191 to 0.3188 seconds. Maximum snapshot was 44469 bytes. Slowest cold group took 0.6458 seconds. These are development cases.
