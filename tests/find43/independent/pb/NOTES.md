# gp_b

Include `gp_b.h` after `contract.h`. Each round rebuilds projections from every observation, picks pivots by powers of two in differences and fits coefficients with u32 wraparound. Compare node counts and constant lengths for individual terms, quadratics, branches and composed transforms. Fixed stack arrays hold a roughly 114 KiB feature pool. No state persists between rounds.

The initial version passed 9/15. Additive pairs and outer remainders motivated equal-row elimination, modular linear fits and composed projections. The revised version passed 15/15 development cases. Starting at six points and adding first counterexamples took 22 calls to verify 585 points per case. Of 500 additional batches, 310 yielded answers consistent with all observations. Mean time was 173 µs and maximum 1.42 ms, above the 1 ms target. Complex branches can cause abstention. The host verifies generalization.

```sh
bin=$(mktemp)
cc -std=c11 -O2 -Wall -Wextra -Werror -I../../../../compiler check.c -o "$bin"
"$bin"
rm "$bin"
```
