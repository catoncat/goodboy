# Two independent splits L

Each split has 97 tasks. Only the evaluator sees the bank, categories and expressions. Solvers receive sampled input/output triples.

## Interface

Import `problems(split, seed)` from standalone Python 3 file `bank.py`. Use integer split 1 or 2 and integer seed 0 through 4294967295. Each call returns a fresh ordered list of pairs. The first problem is fixed per split. Independent local random generators shuffle the remainder by split and seed without changing membership. Use the same Python version for exact order.

## Construction and limits

Two sets of hand-written formulas were expanded into single-character prefix trees. They vary evaluation order, branching and nonlinearity and mix difficulty levels. The first task of each split was selected before sample screening and combines several primitives. The course and solver were unavailable. The evaluator checks cross-course duplication.

The verifier parses independently from right to left. It checks node bounds over the 57 × 57 integer grid, deduplicates across splits by full-grid output digest and compares vectors directly over the central 7 × 7 grid. Each task needs at least 8 distinct results, no more than 21 cells per value and variation in at least 4 rows and 4 columns. It screens one-sided absolute values and dead or rarely active extrema branches.

Seed 510073 produced 64 panels of 12 distinct coordinates from the central 11 × 11 grid. Each panel checks output vectors across both splits. This measures separation within the bank only.

## Replay

Run here with Python assertions enabled.

```sh
nice -n 15 shasum -a 256 -c freeze.sha256
nice -n 15 python3 -B verify.py
```

`validation.txt` records the frozen run. `freeze.sha256` covers only `bank.py`.
