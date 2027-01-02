# Eight-switch bank G

The Python 3.11+ standard-library module `author.py` performs no file I/O on import. Each call to `tasks()` returns a fresh, fixed-order `list[tuple[str, bytes]]` of internal family names and 256-byte truth tables. Read input x as `table[x]`. Switch k corresponds to `1 << k` for k from 0 to 7.

## Evaluation

Start each device with empty records. The solver chooses inputs adaptively, predicts the full table after 24, 48 and 96 probes and looks for disconfirming measurements. Only the evaluator sees family, order, source, unseen readings and other device records. The bank contains no solver and uses no solver-based selection.

## Design and checks

The four families use spatial partitioning, local interactions, sequential state changes and conditional wiring. Each uses six mechanisms with four scales or parameter sets per mechanism. Fixed integer permutations change wiring, polarity and reading encodings only. Each query starts from the same initial state. Global regularities coexist with rare exceptions. Difficulty at each budget was unknown during construction.

Run locally with assertions enabled.

```sh
shasum -a 256 -c freeze.sha256
nice -n 15 python3 -B -S author.py | diff -u validation.txt -
```

The checks traverse all 1,024 undirected single-switch edges per table. A single changed reading along an axis establishes dependence. Besides bytewise deduplication, the signature sorts four output frequencies, changing-edge counts by direction and incident changing-edge counts by vertex. These are invariant under switch permutation, polarity flips and output relabeling. All 96 signatures differ.

The ordered dataset digest hashes the concatenation of the ASCII family name, a zero byte and 256 reading bytes for each device. `freeze.sha256` covers the source separately.
