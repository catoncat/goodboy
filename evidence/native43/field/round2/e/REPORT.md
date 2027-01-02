# E2: extrema as row coverage

An extremum copies one operand per row. Absolute value changes only the sign condition. Each candidate has a 12-bit coverage mask. At least one operand must cover six rows and their union must cover all rows. The solver verifies survivors directly, replacing separate cases for bounds and signs. Negation costs one operation. Arithmetic joins favor three nonzero rows with large input products. Search starts at cost seven and expands negation, magnitude, doubling and outer additive shells only on failure. Chains stop at 96 and branch pairs at 250,000 per round. Zero products can be missed. Input limits match E1. Attempts count insertion requests, projection lookups, branch masks and executed pairs, with version-specific units.

| Development run | Pass | Wrong | Unsolved | User CPU s |
| --- | ---: | ---: | ---: | ---: |
| Fresh 360, E1 | 270 | 74 | 16 | 0.27 |
| a simplified | 263 | 73 | 24 | 0.13 |
| b expanded residuals | 277 | 74 | 9 | 0.44 |
| c bounded branches | 276 | 71 | 13 | 0.31 |
| e sorted projections and capped buckets | 276 | 70 | 14 | 0.19 |
| Extra 540, E1 | 379 | 95 | 66 | 0.49, 0.45 |
| Extra 540, E2 | 382 | 98 | 60 | 0.38, 0.40 |

Both passed 63 original tasks. On extra, generated after selecting e, 270 random trees gave 170 → 169 passes and 270 repeated structures gave 209 → 213. CPU averaged 0.87 → 0.72 ms/task. Repeats were byte-identical. The results do not establish broader generalization.

Source shrank 7,586 → 4,692 bytes, gzip -9 3,157 → 2,053, arm64 executable 50,672 → 34,056, static data 14,385,152 → 5,226,496 and extra peak RSS 4,587,520 → 4,243,456. Both use only libSystem. Python generates and checks data. See `costs.txt`. In the original workspace, `bench.py` and `extra.py` regenerate fresh and extra without arguments or check 116 points with a result file. Raw records use `.out/.time/.score` and `.extra/.etime/.escore/.repeat/.rtime`. The selected `solve.c` matches `e.c`.

In a fresh copy of the original `second/` workspace run the following commands.

```
nice -n 15 shasum -a 256 -c hashes.txt
nice -n 15 cc -O3 -std=c11 solve.c -lm -o check
nice -n 15 /usr/bin/time -l ./check < extra.in > check.out
nice -n 15 python3 extra.py check.out
```
