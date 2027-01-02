# Offline search for matrix multiplication kernels

2027-01-01, Apple M4, macOS arm64, Apple Clang 21.0.0. Serial execution in one process without CPU pinning or a fixed frequency. Run `python3 tools/mm_search.py` to repeat. Adding `--save` overwrites [mm-m4.csv](mm-m4.csv). Neither compiler nor entry includes the offline search.

The original kernel repeatedly read and wrote an entire output row at every k. Round one generated 30 explicitly unrolled M×N register tiles with 6 to 24 independent two-lane double accumulators. Wide tiles incurred tail costs on small rectangles and odd widths. The 8×2 tile won training. Round two tried compact two-column loops over nine row heights, each with single and paired loads of adjacent left-hand elements, for 18 candidates. Paired loads still consume k before k+1, preserving addition order.

Training used 11 shapes excluding 120×120×120. Each shape ran nine rounds in shuffled candidate order, batching small matrices. Per-shape speedups use median invocation time and aggregate by geometric mean. Verify before each shape and after every batch. All variants compiled with `-O3 -ffp-contract=off`. A scalar reference accumulates by increasing k, comparing mixed-sign fractional doubles bitwise. Each build also checked 50 small boundary cases. Scalar and NEON versions of the final function each passed 62 ASan/UBSan checks. M4 release assembly contained no fused multiply-add.

| Kernel | Training vs original | Nine held-out shapes vs original | Median µs at 120×120×120 |
|---|---:|---:|---:|
| Original row loop | 1.000× | 1.000× | 172 |
| Best explicit 8×2 | 1.795× | 1.529× | 116 |
| Best compact 8×2, paired loads | 1.887× | 1.627× | 116 |
| Linked general implementation | Excluded from selection | 1.656× | 116 |

Only after choosing both winners did the test open the holdout. The smallest shape, 3×5×13, used scalar fallback at 0.089 µs versus 0.088 µs original. The general function handles an odd final column and inner dimension separately, then runs the original loop on remaining rows. It has no task, seed or specific-size branches. The small difference between installed and generated compact loops is inconclusive.

These are kernel times excluding data generation, reduction and communication. They cannot predict Neoverse-N2 or full-task results.
