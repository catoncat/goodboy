# Four sorting slides

Four indistinguishable boxes weigh 1, 2, 3 and 4 units. Sort them in increasing order through adjacent mechanisms and instruments. Each action occupies the station.

| Physical buttons | Effect | Ticks |
|---|---|---:|
| 0, 1, 2 | Inspect one adjacent pair. D means left heavier, U right heavier | 1 |
| 3 | Read all three comparisons, e.g. DUD | 2 |
| 4, 5, 6 | Gravity swap, legal only if the left box is heavier | 1 |
| 7, 8, 9 | Mechanically put the lighter box on the left, paying even if sorted | 3 |

Mechanical actions are silent. Never probe by trying a gravity swap. Guarantee the deadline for every start and minimize the worst-case number of instrument operations, counting a full panel once. At each reply recompute optimality and prefer the earliest console position.

Arguments give manifest, deadline and console order. `all` permits all 24 permutations, `edge` requires the first heavier than the second (12 starts) and `pallet` requires the first heaviest (6). Consoles change IDs only.

## Case selection

Independent minimum deadlines by reading limit follow. Enumeration through 18 readings showed no further decrease. A silent plan already fits in 18 ticks.

| Manifest | 0 | 1 | 2 | 3 | 4 |
|---|---:|---:|---:|---:|---:|
| all | 18 | 13 | 11 | 10 | 9 |
| edge | 16 | 13 | 11 | 10 | 9 |
| pallet | 12 | 9 | 8 | 8 | 8 |

Use every distinct threshold and one tick below the tightest. Reverse button order at the infeasible, tightest and first silent thresholds. This yields 25 conditions fixed before running the toolchain. `cases.tsv` omits answers.

## Reproduce

Run `python3 -B tests/practice43/final/final3/judge.py` with `--goodboy` or a precompiled `--solver` taking three arguments per case, returning Goodboy source on success or exit 3 with empty stdout.

The oracle uses sets of four-tuples. Query cost follows the slowest reply, and mechanical actions apply to every possible permutation. Ignoring self-loops, effective mechanical moves reduce total inversions and queries consume budget. Reinstate no-op moves for tie reconstruction. Rename only entry points for combined compilation, pass just case ID and readings, and check all outputs. Baseline results were 6 infeasible and 282 matching paths across 19 plans.

## Frozen memory

```sh
nice -n 16 python3 -B tests/practice43/final/final3/judge.py --memory evidence/practice43/final/course.mem --plans
```

Omit `--plans` for controller only. Compile `controller --memory` once and launch with each row. Generate each `plan --memory` separately and compile feasible outputs. Start a fresh process per true state, verify actions and provide answers only after expected questions. Failure requires exit 3 with no controller action or plan file. At first queries, EOF and unknown input must produce exit 2 without further actions.
