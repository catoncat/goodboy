# Implication by two conditions jointly

This post-hoc check reads only `cases.txt` and `pairs.txt` from three public groups, excluding generators and answers. It uses an independent proof and replay method. Some problem design overlapped, so this adds no new blind cases.

Each constrained start and target defines a language. Their intersection is the accepted set. Number non-wildcard conditions from zero in input order. Both sides must share the ordered action alphabet. Put the smaller state space on the left, preserving input order on ties, and record any `swap`.

- For each left condition find a right condition implying it and record that witness in `forward`. This establishes right-to-left implication.
- For each right condition find zero, one or two selected left conditions whose conjunction implies it. An empty premise is true. Store indices in `backward` to establish left-to-right implication.
- Verify every implication in the synchronous product graph. Begin with the vector of specified starts, apply one common action to every component per edge and reject a reachable vector satisfying all premises but violating the conclusion. The root covers the empty word. Induction gives coverage of all lengths. Discovery uses byte-table BFS. Independent replay uses DFS on the original integer tables and shares only parsing. Certificates contain no solution.
- These conditions suffice but may miss equivalence. A failed implication rejects only that implication. Missing coverage or insufficient work returns `?`. Permuted alphabets and nondeterministic transitions are outside scope.

## Reproduce

Run here with `ROOT` set to an absolute Goodboy project path.

```sh
python3 -B check.py "$ROOT" --save certs.json > checks.csv
python3 -B check.py "$ROOT" --verify certs.json > replay.csv
python3 -B small.py > small.txt
```

`python3 -B check.py "$ROOT"` prints discovery and independent replay. `--verify` skips discovery. Each problem starts with a fresh 60,000-vertex allowance. Both passes count the original graphs and each registered product vertex, including failed attempts. These counts measure neither time nor reads. Earlier checker costs belong to their own experiment.

| Group | Certified | Discovery total | Replay total | Largest combined case | Two-condition reverse checks |
|---|---:|---:|---:|---:|---:|
| finalA | 24/24 | 66,131 | 17,810 | 7,973 | 84 |
| finalB | 24/24 | 45,193 | 5,530 | 4,079 | 126 |
| freshA | 24/24 | 260,394 | 23,056 | 40,924 | 450 |

Two states and two actions with two targets or wildcard per start give 144 tables. The all-start oracle classified all 20,736 ordered pairs and found 1,860 equivalent. Certificates proved 1,120, conservatively left 740 unknown and made no false claim. Tampered certificates were rejected. Certifying all three groups does not imply general completeness or change frozen results.
