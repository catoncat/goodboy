# B3: tight supporting planes

Goodboy compiled and checked each of six functions on 3,249 inputs. Both versions passed. B2 first needed a bike_legs counterexample at (−1,0). B3 passed immediately. Solver calls fell from seven to six and attempts from 1,146,957 to 20,520.

For integer slope pair (a,b), the greatest intercept touching a sample without crossing others is min(f−ax−by). Negation handles the opposite direction. Bitset dynamic programming selects a low-cost covering envelope. When divisibility permits, try zero intercepts and homogeneous subexpressions first. Fall back to semantic search. Attempts add slope tests and coverage transitions to B2's counters. Slopes are bounded by ±6 and intercepts by ±64. Independent validation remains necessary.

Five synthetic families of 40 cases cover homogeneous, shifted and combined envelopes, random branches and mixed arithmetic. All use the same observation positions and full-domain checks. B2 passed 126, homogeneous then general envelopes 152 and B3 155. With new seeds after freezing, passes rose 131 → 165 and CPU fell 0.37 → 0.26 s. This distribution favors the new hypothesis. The second application remained withheld. Original records include `base*.log`, `final*.log`, `*.score`, `*.out`, `*.time` and `repeat/`.

Use a new output prefix in the original `third/` workspace. See the [common replay procedure](../../README.md) for archived evaluations.

```sh
nice -n 15 sh -c '
set -e
shasum -a 256 -c freeze.sha
sh app.sh replayNew
cc -O2 stress.c -o stress
sh test.sh baseline
sh test.sh solve
'
```
