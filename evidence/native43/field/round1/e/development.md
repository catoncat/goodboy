# E1: three-point inversion and branch coverage

The standalone C solver enumerates expressions through length seven and merges identical vectors of 12 observed outputs. It adds negation, absolute value, doubling and squaring. Three dispersed nonzero target rows index inverse arithmetic joins, enumerating signs under absolute value. Every match is checked across all rows. Extrema require both branches within bounds and complete union coverage. For abs(min(A,B)), both must reach at least −g and one must equal −g or the minimum must equal g. Bitmasks encode these conditions. At least one branch must touch six rows. Ranking favors short descriptions and shared subexpressions. Failure triggers removal of one simple outer operator and a retry. Zero projections can miss products. Inputs outside ±32 or targets outside ±2⁶⁰ trigger abstention.

Attempts include vector generation with duplicates, inverse lookups, branch scan entries and folded-extrema pair checks. Bucket comparisons and ordinary mask merges are excluded. Development mean was 90,525.19.

| Version | Pass | Wrong | Abstain | CPU ms/task |
| --- | ---: | ---: | ---: | ---: |
| v0 length 7 | 31 | 2 | 31 | 0.137 |
| v1 root joins | 57 | 3 | 4 | 0.500 |
| v2 inversion and coverage | 61 | 3 | 0 | 0.224 |
| v3 expansion and ranking | 62 | 2 | 0 | 0.867 |
| v4 folded extrema | 63 | 1 | 0 | 1.124 |
| v5 frozen | 63 | 1 | 0 | 0.726 |

Single-batch timings fluctuate. V5 peak RSS was about 4.35 MiB. Task 21 supports x+1+y² on all samples but row 29 at (−20,0) expects 0 instead of −19. A 128-task development set selected fallback behavior. V4 scored 95/16/17 versus 100/19/9 for v5 at 0.843 ms/task. Original inputs and outputs used `dev.in`, `dev/` and `work/`. Build v0 with `v1.c -DBASE`.

The commands below refer to the original development workspace.

```
nice -n 15 cc -O2 judge.c -o judge
nice -n 15 sh work/run replay
nice -n 15 python3 work/probe.py
nice -n 15 work/a < work/probe.in > work/replay-probe.out
nice -n 15 python3 work/probe.py work/replay-probe.out
shasum -a 256 solve.c
```
