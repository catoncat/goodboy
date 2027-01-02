# Held-out bank I

Only the evaluator sees the bank, categories, seeds and verification files. Search receives observations according to protocol.

## Interface

Standalone `bank.py` requires only the Python 3 standard library. `problems(split, seed)` takes integer split 1 or 2 and a seed from 0 to 4294967295 inclusive. It returns a fresh ordered list of 66 (category, prefix program) string pairs. Invalid input raises `ValueError`.

Each split has a preselected first problem. Other structures were expanded into allowed symbols, reviewed and frozen. A local generator for each split uses the seed to order the last 65 tasks and assign input roles. Split membership stays fixed and global random state is unchanged. Record Python version, split, seed and digest for replay.

## Checks

Run here. Verification prints aggregate data only.

```sh
nice -n 15 shasum -a 256 -c freeze.sha256
nice -n 15 python3 -B verify.py
```

- Check 68 seeds per split including endpoints for first-task stability, order reproducibility, independent return objects, alphabet, tree completeness, length and operation count. The splits have 50 and 56 tasks with 5–9 operations.
- Evaluate two integer squares node by node and record magnitude bounds. Store both argument orders for every task. Exact vector comparison rules out identical behavior between tasks even across different seeds and splits.
- Measure output diversity, modal share and adjacent variation along both axes. Replace each operation with each direct child in turn and measure changes across the grid. Report the least favorable values. This screens nearly inactive structure without proving minimality.
- After freezing, an independent seed produced 1024 draws of 12 distinct small-square coordinates shared by all tasks and input permutations. In 4 draws at least one pair agreed at every sample. This is a batch count. Twelve points cannot guarantee unique identification of arbitrary programs. The main evaluator supplies the official sampling and equivalence tests.
- This bank was developed without the course, solver or other banks. Deduplication covers only these two splits.

`validation.txt` records the run including CPU and memory. `shasum -a 256 bank.py > freeze.sha256` generated the manifest.
