# Regression tests for locality-aware sorting

2027-01-01, Apple M4, macOS, system cc -O3, one thread. The [experimental candidate](../tools/candidate_order.c) was compiled separately in place of [order.c](../runtime/order.c). The public runtime stayed unchanged.

## Eligibility

Run extra checks only when the original AUTO selector chooses counting sort. Require 24–80 Ki elements, span 131072–262144 and span between two and eight times the length. The top 10 bits must be constant so 11-bit radix sorting needs at most two passes. Keep the original behavior across 22-bit boundaries, for very wide ranges, small or monotone arrays and explicit algorithm choices.

1. The [initial experiment](locality-order.md) counted distinct 4 KiB regions of the count table in each of four windows of 64 consecutive keys. Continue only if their sum exceeds 106. Subtract the measured minimum before indexing the bitmap.
2. Few distinct keys at widely separated addresses can give a high page count. Six initial cases with 64 unique keys gave a geometric mean AUTO/page-only ratio of 0.694×. Add a guard sampling eight more windows of 64 consecutive keys. Switch to wide radix only if the 512 observations touch at least 481 distinct 16-bucket regions. This threshold came from the repetition ablation and lacks cross-CPU validation. The six cases recovered to 0.993×.

The second test runs only if the first passes. Each call reads at most 768 extra keys and uses bitmaps of 32 and 2048 bytes. Both algorithms return the full sorted index.

## Results

All ratios are unchanged AUTO time divided by candidate time, including sampling. Warm up once per case and measure seven alternating rounds, nine for the original counterexamples. Test both tie directions and reverse implementation order each round. Compare per-case median times across rounds before aggregating ratios.

| Input | Cases | Geometric mean | Median |
|---|---:|---:|---:|
| Previously held-out set | 84 | 1.123× | 1.000× |
| Add 19217 to all keys | 18 | 1.211× | 1.004× |
| Maximum key UINT32_MAX | 18 | 1.223× | 1.019× |
| Cross a 22-bit boundary | 18 | 1.010× | 1.000× |
| Narrow range of 4096 buckets | 18 | 0.990× | 1.000× |
| Span 1321951 | 18 | 0.990× | 1.000× |
| Random full-range u32 | 18 | 1.006× | 1.003× |
| Only 64 distinct keys | 18 | 0.990× | 0.998× |
| Length and span boundaries | 36 | 1.091× | 1.004× |
| New seeds, 49–3001 distinct keys | 36 | 0.964× | 0.994× |
| New seeds, 7717 or 12323 distinct keys | 12 | 1.426× | 1.373× |
| Original shuffle and sparse-swap pair | 2 | 1.286× | 1.328× |
| Public 100000 keys and 4096 buckets | 24 | 0.986× | 1.000× |

The original shuffle dropped from 154.5 to 93.0 µs. Sparse swaps moved from 97.0 to 97.5 µs. Public-size inputs fell back with no observed speedup. The worst first-run ratio was 0.234× with 67679 elements and 1871 keys. Five independent groups of fifteen rounds yielded a median 0.993× and range 0.986–0.997×. The table retains the first run. Two public outliers similarly gave 1.000× on retest. These short runs cannot bound worst-case time. Fixed sampling positions may misrepresent the whole input.

## Reproduction details

Compile both implementations with the same flags, adding `-Drc_order=baseline_order` to the baseline before linking. Call both on each array and compare every index to stable byte radix. ASan and UBSan passed 320 cases, along with 2048 order unit tests. Folds of all 24 public inputs matched the [published answers](https://compilerbench.github.io/leaderboards/data/numbers.json).

See [locality_probe.c](../tools/locality_probe.c) and [locality.py](../tools/locality.py). Shifted, boundary-crossing, wide, narrow and 64-key groups used length/span pairs (26003, 151107), (47309, 211997), (66551, 230031). For each, use layouts 0, 1, 2, 4, 5 and 6 and seed 75301 + 7919 × pair index + 73837 × layout index, both zero-based. The shifted group uses block length 173, five streams and short runs of 17. The boundary grid takes each length 24576 or 81920 and span 131072 or 262144 together with their immediate neighbors in a Cartesian product.

Build and check the candidate independently from the repository root.

```sh
mkdir -p build
cc -std=c11 -O3 -Wall -Wextra -Werror -Iruntime \
  tests/order.c tools/candidate_order.c -o build/test-candidate-order
build/test-candidate-order
```
