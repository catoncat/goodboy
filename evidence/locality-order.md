# Sorting counterexamples and memory locality

2027-01-01, single-threaded Apple M4. Restrict inputs to count tables fitting 1 MiB with span at most eight times the length. The runtime and original AUTO policy are unchanged. [Measurements](locality-m4.csv)

## Competing signals

[Rows 28 and 39](order-m4.csv) share the same 49,152 keys and span 200,003 but favor different algorithms. Recheck those rows only after freezing the rules. Sample 64 consecutive keys at one, three, five and seven eighths of the array.

- D counts descents among the 252 adjacent pairs.
- J counts absolute jumps of at least 1024.
- P partitions the table into 4 KiB regions of 1024 buckets. Sum the number of distinct regions touched per window. This approximates working-set size without measuring hardware cache events.

Fit a tree of depth at most two on 72 synthetic cases, selecting by log time with at least four examples per leaf and at least 1% gain per split. Choose counting sort or 11-bit radix. Freeze and rebuild before measuring 84 unseen inputs and then the two original counterexamples. Ratios include sampling, dispatch and sorting and divide AUTO time by candidate time.

| Features | Switch to 11-bit radix | Held-out geometric mean | Held-out median |
|---|---|---:|---:|
| D | D > 126 | 0.989× | 1.000× |
| J | 129 < J ≤ 251 | 1.115× | 1.004× |
| D, J | 129 < J ≤ 251 | 1.112× | 1.001× |
| P | P > 106 | 1.125× | 1.003× |
| D, J, P | P > 106 | 1.125× | 1.004× |
| J, P without D | P > 106 | 1.123× | 1.000× |

Fixed counting and fixed wide radix gave 0.999× and 0.845×. The same rule varied slightly by timing position. P alone picked the faster algorithm on 75/84 cases, D on 48. For P, 24 cases improved over 5% and the worst ratio was 0.960×.

## Discriminating distributions

Each group covers 12 cases. Features are medians and time ratios geometric means. Counting/radix above 1 favors radix.

| Held-out layout | D | J | P | Counting / radix | AUTO / page policy |
|---|---:|---:|---:|---:|---:|
| Global shuffle | 125 | 250 | 216 | 1.532 | 1.524 |
| Sparse swaps | 6 | 12 | 12 | 0.567 | 0.994 |
| Shuffle within 257-key blocks | 126 | 2 | 10 | 0.560 | 0.995 |
| Permute 23-key blocks | 6 | 12 | 16 | 0.646 | 0.995 |
| Interleave five sorted streams | 50 | 252 | 20 | 0.915 | 0.999 |
| Alternate ends | 126 | 252 | 10 | 0.713 | 1.001 |
| Global shuffle then sort runs of 17 | 16 | 232 | 218 | 1.512 | 1.518 |

Local and global shuffles have similar descent frequencies and opposite winners. Alternating ends gives long jumps between only a few regions. J learned an exception at 252. Two global shuffles also reached 252 jumps and fooled J. P classified both correctly. Removing descents left the full tree's decisions unchanged.

The original global shuffle gave P=223 with AUTO and page times of 159.5 and 95.5 µs. Sparse swaps gave P=9 and 107.5 versus 105.5 µs. These results cover neither other CPUs nor narrow keys or complete competition programs.

## Reproduce

Training and held-out seeds were 42377 and 42378. Lengths and spans changed, local blocks went from 64 to 257, permuted blocks from 128 to 23, streams from two to five and short runs from 8 to 17. Alternating ends appeared only in the holdout. After warm-up run three rounds per case or seven for original examples. Rotate start order, repeat in reverse and alternate tie direction. Take the median of paired averages. Verify full indices against stable byte radix.

```sh
python3 tools/locality.py --replay evidence/locality-m4.csv
python3 tools/locality.py --csv /tmp/racce-locality.csv
```
