# C3: residuals and piecewise linear inference

The comparison uses `frozen.cpp` from round 1 and the standalone `solve.cpp` identified in `hashes.sha`. Only `first.boy` was available.

| Version | First pass | Final | Attempts |
| --- | ---: | ---: | ---: |
| C1 | 5/6 | 6/6 | 1,091,078 |
| C3 | 6/6 | 6/6 | 440,199 |

Goodboy verified 3,249 inputs in [−28,28]² before compilation. C1 needed feedback at (−1,0) for bike_legs. C3 inferred `max(-x-2y,2x+y,y-x)` in 3,589 attempts versus 591,946.

For each small integer slope, min(f−ax−by) yields the tight lower supporting plane. Negation gives its dual. Initially each plane needs three noncollinear contacts. Subset dynamic programming chooses a cheap full cover, relaxing support if necessary. Strip a simple term or factor for residual fitting, leaving zero-factor rows unconstrained. Slope checks and coverage transitions join C1's counters.

Full-domain synthetic checks gave 125 → 143 successes on 200 cases. In 160 mixed tasks, the baseline passed 74, supporting planes alone 76 and residuals 89. Relaxing short-expression replacement did not help. New sample positions and seeds yielded 94/36/30 → 121/36/3 correct/wrong/unsolved. Piecewise-linear synthetic data favor this method. A finite sample may miss an entire branch.

Original records include `baseline*.log`, `final*.log`, `out*.boy`, `final*.boy`, `observations.in`, `harness.py`, `mixed.py`, `postfreeze.py` and corresponding raw outputs.

Use a new output prefix in the original `third/` workspace. See the [common replay procedure](../../README.md) for archived evaluations.

```sh
shasum -a 256 -c hashes.sha
nice -n 15 c++ -O3 -std=c++17 solve.cpp -lm -o solve
sh derive.sh replay
nice -n 15 python3 postfreeze.py solve
```
