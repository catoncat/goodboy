# D1: indexed subtree completion

Each task starts with 12 observations and no prior state. Enumerate by length up to nine bytes, merging equal outputs into at most 99,999 vectors. Linear projections index additive complements, then all points are checked. Extrema test a one-sided bound and pair disjoint mismatch masks, retaining the cheaper representative. Absolute values and short products filter at the largest target magnitude. Longer products index absolute quotients on nonzero targets before verifying every row. Zero minus a subtree has near-unary cost. The bounded search is incomplete. Abstain for coordinates beyond ±28 or target magnitude over two billion. Nine-byte subtrees have at most five leaves and magnitude at most 28⁵. Long products use 64 bits.

Attempts include generated candidates, additive queries, coverage pairs, short-pair operator classes (five or one depending on sign), factor filtering, duplicates and early rejection. Counts appear in `work/final.out` and `work/final.rand` in the workspace.

| Version | Development pass/wrong/unsolved | Synthetic |
| --- | --- | --- |
| a, length 7 | 56/3/5 | Untested |
| b, length 9 | 58/6/0 | Untested |
| c, absolute value, short products and negation | 62/2/0 | 122/22/6 |
| d, coverage cost and early stopping | 63/1/0 | 122/22/6 |
| e, quotient index | 63/1/0 | 125/22/3 |
| f, clip when all observations are nonnegative | 64/0/0 | 123/24/3 |

The synthetic regression favored e over f. Task 21 first diverged on row 29, predicting −19 instead of 0. Synthetic trees of five to nine operations used a fixed seed and the same judge. Both sets informed development. Twenty-four warm batches totaled 1,536 tasks in 0.22 s CPU (about 0.14 ms/task, 204,490 attempts). The 150 synthetic tasks took 0.15 s (1.0 ms/task, 472,170 attempts). Timing files were `work/warm.time` and `work/final.bench`. Build b from a with `-DDEPTH=9`.

The commands below refer to the original development workspace.

```sh
shasum -a 256 solve.c
nice -n 15 cc -O2 judge.c -o judge
nice -n 15 sh work/check.sh rerun
nice -n 15 sh work/stress.sh rerun
nice -n 15 /usr/bin/time -lp work/solve < work/warm.in > /dev/null
```
