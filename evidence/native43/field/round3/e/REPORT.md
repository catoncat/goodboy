# E3: covering samples with affine extrema

The frozen `solve.c` and second-round baseline `frozen.c` have digests in `hashes.txt`. Only the first application was available. The solver receives no task identity, stored samples or persistent state.

| Metric | E2 | E3 |
| --- | ---: | ---: |
| First complete grid pass | 5/6 | 6/6 |
| Final pass | 6/6 | 6/6 |
| Calls | 7 | 6 |
| Source bytes | 4692 | 6499 |

Goodboy checked 3,249 points per function in [−28,28]², emitted and compiled each accepted program. E2 failed on bike_legs at (−1,0). E3 tried cost ≤6 expressions, then minimum and maximum envelopes with slopes ±6 and intercepts ±10, then E2 fallback. Tight intercepts min(f−ax−by), 12-bit contact sets and minimum-prefix-length dynamic programming gave `max(y-x,-x-2y,2x+y)`. This cannot certify unseen branches. Attempts count insertions, projections, branch scans, checks, slopes and coverage transitions. E3 used 26,008, 4,655, 4,659, 4,657, 1,119 and 71 attempts.

Synthetic batches contain 80 random affine extrema and 80 mixed trees. Start with 12 random points, replace the oldest with a full-grid counterexample and repeat up to six rounds. E2 passed 98. Limiting envelopes to 30 bytes gave 121 and allowing 95 gave 153, unchanged after prioritizing short expressions. New seeds, larger coefficients and larger trees after freeze gave 86/160 → 151/160, split 14 → 78 on affine extrema and 72 → 73 on mixed trees. This distribution favors the new construction. See the original `final*.boy`, `final*.log`, `base*.log`, `observations.in`, `stress*.log`, `fresh.log`, `*.raw` and `*.freshraw`.

Use a new output prefix in the original `third/` workspace. See the [common replay procedure](../../README.md) for archived evaluations.

```
nice -n 15 shasum -a 256 -c hashes.txt
nice -n 15 sh run replay
nice -n 15 cc -O3 -std=c11 frozen.c -lm -o frozen
nice -n 15 python3 fresh.py frozen solve
```
