# Third freeze: probing a successor snapshot

Across the [first](observer-results.md), [second](orbit-results.md) and [third](third.md) freezes, none of three new applications yielded a program on first contact. Energy and displacement passed new histories only after redesign. Packing remained unsolved.

## Six probes at two depths

Displacement (`extra`) was a development task. Appending 0, 1 and −3 separately gives four readings including the original and six pairwise differences. The control repeats these probes at the same snapshot. The two-level method repeats them on the successor obtained by appending zero. One difference per level gives 36 coordinate pairs. The three counts are successive survivors of checks for the reading increment, first-coordinate update and second-coordinate update.

| Configuration | Training appends | Survivors | Future readings |
| --- | ---: | ---: | ---: |
| extra-flat, repeat | 1088 | 33 / 0 / 0 | No program |
| extra-lag, two levels | 1088 | 18 / 9 / 9 | 2048/2048 |
| extra-restore, new seeds and default order | 2048 | 18 / 9 / 9 | 2048/2048 |
| sliding-all, known window | 2048 | 18 / 9 / 0 | No program |
| final-default, held out | 2054 | 0 / 0 / 0 | No program |
| final-lag, two levels only | 1088 | 0 / 0 / 0 | No program |

Each run creates 32 histories. Two levels alone consume 128 transitions plus 160 × 6 probes. The default first tries the original method, then consecutive probes, then two levels. Counts reflect actual operations. Each successful run needed 32 × 6 calibration appends. Initial readings matched 32/32 and are excluded from future scores.

## Recovered coordinates

[Two levels](observations/extra-lag/plan) and [new seeds](observations/extra-restore/plan) selected difference 5 at both levels, `R(−3)−R(1)`, scoring 71 and generating identical programs. The [displacement rule](../../tests/native43/extra.c) adds `(x−p−v)²/100` at position p and previous velocity v. Expanding the differences gives

```text
z = 2(1+p+v)/25      w = 2(1−p)/25
y′ = y + (x+1−25z/2)²/100
z′ = w + 4x/25       w′ = 2(1−x)/25
```

Together the differences recover position and velocity. Reconstructing histories with seeds 3925471 and 873915, replaying recorded inputs and aligning `blind.csv` with `blind-w.csv` by start and step verified 2,080/2,080 coordinates per variable and 2,048 updates per formula in each batch. Initial lengths were 241–10,000 and 336–9,277. True positions and velocities were used only afterward.

## Failure on a new task

The [packing rule](../../tests/native43/final.c) seals each 36 positive items and 48 negative items separately. Starting at 12 boxes, adding 8 could yield either 13 or 12. The default two-level probes 7, 8 and 4 are all positive. Histories [1,−1] and [1,−47] agree under every such probe but appending −1 gives 0 and 1. The probes miss the return-line remainder. Both configurations exited 2 during training without future predictions.
