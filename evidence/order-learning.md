# Offline strategy selection for stable sorting

2027-01-01, Apple M4, macOS, one process and one thread, system cc -O3. Both training and inference use only local CPU. See [case timings](order-m4.csv) and [trainer](../tools/learn_order.py).

## Held-out results

Take geometric means of per-case control time divided by new AUTO time. Above 1 favors the new policy. LEGACY is the earlier AUTO. The best fixed training policy was RUNS, which emits monotone input directly or reverses equal-key groups and otherwise uses byte radix.

| Sample | Cases | LEGACY / AUTO | RUNS / AUTO | AUTO wins over LEGACY | Median LEGACY / AUTO |
|---|---:|---:|---:|---:|---:|
| Unseen lengths, spans and duplication | 320 | 2.365× | 1.342× | 194 | 1.200× |
| Held-out two-run layout | 80 | 1.626× | 1.920× | 49 | 1.061× |
| Official sort check | 24 | 0.993× | 2.270× | 5 | 0.995× |

In the first set, geometric mean speedups over LEGACY were 1.548× shuffled, 1.018× increasing, 13.700× decreasing and 1.449× with few swaps. Decreasing inputs drove most of the improvement. On two runs, AUTO beat even a retrospective choice of the best fixed INSERT by 1.269×. The worst first-set ratio was 0.405.

Official inputs with 100000 keys and 4096 buckets were excluded from selection. Both policies counted, at 94.00 and 94.75 μs median for old and new. Separately compiling the original C to exclude shared feature scanning produced ratios of 2.305×, 1.641× and 0.967×. **The official sort showed no gain and may be slightly slower.** These timings cover index generation only. Linux ARM64 full-program tests remain separate.

## Method

1. Seed 390271 generated 320 training cases with length 8 to 49152 and span 19 to 4294967295, crossing two duplication levels with four layouts. Holdouts changed all lengths, spans, duplication parameters and seeds, adding swapped ascending runs. CSV layout codes are 0 shuffled, 1 increasing, 2 decreasing, 3 few swaps, 4 two runs and 5 official generator.
2. Measure 8- and 11-bit radix, bounded counting, short insertion and monotone handling. Insertion handles up to 128 items. Counting uses at most 1 MiB before falling back to 8-bit radix for excessive or sparse ranges. Verify every candidate's complete indices, monotonicity and tie order in both tie directions outside timing. Warm up once, rotate start and reverse order. Take the median of three paired mean times, five for official inputs. Training CSV auto retimes the old rule. Fitting reads only the five fixed candidates.
3. Minimize summed log time with a greedy tree of depth at most 4, at least 8 cases per leaf and at least 2% improvement per split. Allowed observations are length, span, span/length and monotonicity. Freeze the C expression, recompile, then generate and measure holdouts. Runtime reads no training cases or timers and calls no model.
4. Handle monotonicity in either direction first. Otherwise use bounded counting for span at most 8 times length, bounded insertion for lengths through 1536 and 11-bit radix beyond. Bounded insertion actually uses 8-bit radix from 129 to 1536. The interface stayed unchanged. Extending the order test through RUNS passed 2048 ASan/UBSan checks. AUTO matched official answers on 24 ordinary and 3 reversed-tie variant inputs.

## Reproduction

Run at repository root. The first command refits archived data. The second repeats timing and holdouts. Machine load may change the tree. Only explicit `--install` replaces the runtime rule.

```sh
python3 tools/learn_order.py --replay evidence/order-m4.csv
python3 tools/learn_order.py --csv /tmp/racce-order.csv
```
