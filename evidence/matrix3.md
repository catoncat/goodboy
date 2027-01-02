# Exact products in matrix multiplication, version 0.3

2027-01-01, Apple M4, macOS ARM64, Apple Clang 21, one thread, alternating order and `-O3 -ffp-contract=off` throughout. These measurements cannot predict the official Neoverse-N2 result.

## Why value representation matters

The [previous search](mm-search.md) used shape and tails. Equal shapes produced the same choice for small integers scaled by `x/8192` and `x/7193`. The former allows an exact-product proof where the latter generally does not. Unconditional fused multiply-add can change binary64 results. Accumulate −1 and 2⁻³⁰−2⁻²⁴, then add (1+2⁻²⁴)(1−2⁻³⁰). Separate rounding gives 0 and fusion gives −2⁻⁵⁴.

The [implementation](../stdlib/mm.c) accepts signed zero and normal values with the lowest 27 fraction bits zero and unbiased exponents from −510 to 511. Each has at most 26 significant bits. A product therefore needs at most 52 bits. The exponent of a nonzero product lies between −1020 and 1023. Every qualifying product is exact. Fusing multiply-add in original k order preserves each rounding point regardless of accumulator precision within binary64. The guard reads bit patterns directly. The original kernel handles missing ARM64 NEON, narrow matrices, nonfinite and unproved values.

## Ablations

[Fourteen training shapes](matrix3-train.csv) covered 30 candidates and one baseline. Shuffle order for seven rounds per shape and compare bits. Retaining the 8×2 register layout and enabling proven fusion alone gave a geometric mean 1.084×. Paired loads gave 1.461× at 4×8 and 1.451× at 8×4. The selected 8×4 shares the original height of eight. Two trailing columns can fall back to the previous kernel instead of scalar dot products. Selection depends on data and layout, with no job, seed or exact order checks.

A full sequential scan of both inputs gave only 0.921× on training cases with a bad final element. The revised guard checks endpoints first, then verifies every element used for fusion. Endpoints can reject early but never authorize alone. Sparse interior exceptions can still waste a scan.

## Frozen comparison

[Twelve additional shapes](matrix3.csv) ran twelve rotated rounds per distribution and shape including all guards. Ratios divide old time by new time, taking per-shape medians and then a geometric mean. Order 120 is a single point.

| Input | Twelve-shape mean | Order 120 old / new, µs |
|---|---:|---:|
| Mixed signed short-significand fractions | 1.450× | 107.00 / 65.33 |
| General binary64 fractions | 1.000× | 108.17 / 110.00 |
| Only last element fails | 1.004× | 110.00 / 107.83 |
| Only interior 7/8 point of right matrix fails | 0.936× | 107.00 / 113.33 |
| Generate both, multiply and fold | 1.287× | 144.67 / 102.00 |

The worst interior exception measured 0.879× at 41×58×51. The smallest short-significand shape used the old kernel and gave 0.910× initially. Neither frequency nor machine sharing was controlled. Standalone Mach-O object code grew from 2,068 to 4,100 bytes.

[Whole-request measurements](matrix3-job.csv) used Goodboy-generated C for matrix.boy and aux.boy. Request parsing and memory reuse were identical. Only the control defined `GOODBOY_MM_NO_FMA`. Send requests individually and await replies, including parsing, allocation, clearing, generation, multiplication, folding and communication while excluding startup. First verify 56 requests at 14 other sizes. Then alternate 14 batches of 112 new requests. All 1,624 answers matched. Order-120 medians fell from 159.232 to 116.401 µs (1.368×) with wins in all 14 batches. Compiling the pre-change file directly gave 161.514 to 121.251 µs with 14 wins.

[Independent checks](../tests/matrix3.c) compare to forced binary64 rounding at every step. Cases include odd and even tails, nonsquare and empty inputs, aliases, sparsity, exponent boundaries, nonfinite values and cancellation, overflow and underflow counterexamples. Compare NaNs by class. All 464 cases passed with NEON, NEON disabled and ASan+UBSan.

## Reproduce

Run from the root. Tools use temporary directories. Optional `--save` overwrites the corresponding CSV. For Linux release settings use `MATRIX_FLAGS='-march=armv8-a+crypto -mtune=neoverse-n2'`.

```sh
python3 -B tools/matrix3_search.py
python3 -B tools/matrix3.py
python3 -B tools/matrix3.py --sanitize
MATRIX_FLAGS=-U__ARM_NEON python3 -B tools/matrix3.py --sanitize
python3 -B tools/matrix3_job.py
```

Search needs ARM64 NEON. The last command uses `build/goodboy` or `GOODBOY`. See [CompilerBench jobs](https://github.com/CompilerBench/leaderboards/blob/main/docs/JOBS.md). The experiment preserves binary64 representation, multiplication order, random sequence and output fold.
