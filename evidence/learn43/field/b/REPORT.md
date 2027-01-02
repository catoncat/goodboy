# Learning which operation to wrap around a subtree

A 100-task course produced a 16,904-byte snapshot. On 92 development tasks the same solver improved from 83 to 85 correct, retained every previous success and used 16.9% fewer attempts. Both gains corrected wrong answers. Inspection of extra points on failed development tasks introduces selection bias.

| Final solver | Correct | Wrong | Abstain | Attempts |
|---|---:|---:|---:|---:|
| Online course |97|2|1|174586|
| Empty |83|4|5|258821|
| Subtrees only |83|4|5|213650|
| Contexts only |83|4|5|258821|
| Full snapshot |85|2|5|215026|

From verified prefix trees, normalize variables in first-occurrence order for subtrees with at least two operations. Replace a nonleaf child with a hole to extract a context. Sort both tables by descending frequency, breaking ties toward shorter structures. Keep 160 each after updates with space for temporary insertions. The final tables held 146 subtrees and 155 contexts. Repeated occurrences within a task count. No points, IDs or rejected hypotheses are stored. Try recurring fragments in both orientations, wrap them with frequent contexts and combine them with base columns for reverse queries. Delay rare subtrees.

For task 10 the cold solution max(x²−y,y) gave 20 at (−1,20) against 19. For task 34, max(y²+x,2) gave 2 at (0,−1) against 1. The course contained 31 occurrences of `a@`. Applying it to recurring square-plus-or-minus-variable terms solved both. Removing either table removed both gains. Tasks 49 and 87 still overfit the samples. Tasks 24–28 remained unsolved. Twelve points do not determine a unique program.

## Search and accounting

Both conditions deduplicate by vectors of 12 values. Addition and subtraction look up complements. Multiplication filters divisibility. Maxima and minima index one-sided bounds and equal rows as bitsets. Under absolute value, try sign choices in two projected rows and verify hash collisions against all rows. Charge one each for seeds, `k_try` candidates including memory, joint feature scans of new columns, bitset partner queries, pair-length scoring, complement queries, projection insertions, sign lookups and absolute-value mask pairing checks. Charge hit construction too. The cap is 16000. Learning counts verified trees only. Query CPU totaled 17050 microseconds cold and 15878 learned in one noisy run.

## Replay and failed variants

The second script ablates half the snapshot at a time before independently reloading the original.

```sh
shasum -a 256 -c freeze.sha256
nice -n 15 python3 -B practice.py > work/recheck.csv
nice -n 15 python3 -B work/ablate.py > work/recheck-ablate.csv
```

Versioned .h, .csv and .log files in work hold code, task outputs and totals. Base scored 65→65. v1 reused fragments alone for 77→77. v2 reached 80 with excess combinations. Earlier search in v3 reached 79. In v4 and v5, learned frequencies enabled inverse absolute value for 77→83 and 77→85. The force control reached 83 by granting that general operation to cold search too. The final and ablate records retain that improvement in both conditions to isolate learning.
