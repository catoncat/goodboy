# Eight-switch task generator

Only an individual reading at a requested configuration is available to the solver. During held-out evaluation the judge keeps the family, ordering, code and complete tables private. With Python 3.9+ and its standard library, `author.tasks()` returns 144 pairs of (family, bytes). Index each table by configuration, with bit 0 least significant. Each call resets local random state and returns a fresh list. Compare the ordered dataset digest in `validation.txt` across environments.

## Construction and counterexamples

| Family | 2 bits | 3 bits | 4 bits | Structure |
|---|---:|---:|---:|---|
| Dial | 8 | 16 | 24 | Weighted sum modulo 4 with odd and half-turn steps |
| Weave | 0 | 16 | 32 | Two quadratic forms over the binary field with interactions between every active pair |
| Patch | 0 | 12 | 36 | Constant on a local Boolean cube except for four vertices |

The intended progression from visible increments to pairwise interactions and sparse exceptions was a design expectation. No solver established this order. The low output bit has algebraic degree 1, 2 and the actual dependency count respectively.

- Every Dial has an active switch that changes only the high bit. Parity misses it.
- At least two three-bit Weaves read zero at all-off and all eight singleton settings yet depend on different bits. Summing isolated effects misses interactions.
- At least two four-bit Patches can depart from zero only with exactly two active bits on. All-off, all-on and both one-step neighborhoods fail to distinguish them.

## Why 24 readings?

A uniqueness certificate of at most 24 points exists for each table. Whether an algorithm can find it without knowing the support is a separate question.

Once the true support is fixed, covering all its assignments with every other bit off exhibits an edge that changes the output for each active bit. Every consistent function must retain those bits. Four-bit cases therefore need only 16 points. For three bits, repeat with every outside bit on, giving 16 points and covering any possible extra switch. For two bits, use six rows per active assignment. For the six outside columns choose distinct triples of rows containing the first row as the positions of their ones. Every pair realizes all four combinations. The common all-ones first row exhibits changing edges and the pairs exclude ambiguity from two extra bits, using 24 points. This argument assumes at most four relevant switches.

## Verification

Run here. The self-check traverses all 1,024 undirected edges per table, checking true support, coverage of all four values, unique tables, unique supports within each family, structure, counterexamples and reproducibility. Hash the concatenation of each ASCII family name, a zero byte and 256 reading bytes using SHA-256.

```sh
shasum -a 256 -c freeze.sha256
nice -n 15 python3 -B author.py | diff -u validation.txt -
```
