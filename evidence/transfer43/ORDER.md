# Sensitivity to course order

The original first 10 tasks led to 52 correct out of 58 versus 51 after 100. Across 32 permutations the first ten won eight times, tied ten and lost 14. At 50,000 reads, correct infeasibility proofs count and abstentions do not. Every submitted decision agreed with the frozen independent judge.

| Tasks | Distinct memories | Correct range | Mean | Median | Median batch reads at 2 million per task |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 1 | 47 | 47 | 47 | 1,426,433 |
| 10 | 30 | 46–53 | 50.44 | 51 | 1,395,470.5 |
| 50 | 20 | 50–53 | 51.63 | 52 | 1,345,418 |
| 100 | 1 | 51 | 51 | 51 | 1,412,310 |

Only permutations enter the table. CSV seed 0 records the original order. Changing a prefix changes its membership. Permutations 9 and 29 yielded code 62 after ten tasks, with one gain and two losses over empty memory. All 33 full runs produced 5576, four gains and zero losses. The learner in `ask.boy` sums integer losses independently for each candidate within each group, breaking ties by enumeration order. Complete totals are order-independent.

At 50 tasks the tight budget gave 17 wins, six ties and nine losses versus 100. At two million reads all solved 58, with 50-task memory cheaper in 30 runs, tied once and costlier once. Training on 100 tasks adds 19,545,318 reads. Relative per-task training losses can diverge from test counts and absolute reads.

The tests reuse 58 known cases and overlapping practice sets. No snapshot or policy was selected afterward. Read counts exclude timing.

## Replay

Set ROOT to a built project or offline lab. The standard-library script checks six frozen files, runs training and evaluation serially and writes OUT/order.csv. Fresh processes receive only the memory code, budget and tests. For seeds 1–32, sort zero-based original rows by ascending SHA256 of `order43/<seed>/<row>`.

```sh
python3 -B order.py ROOT OUT
```
