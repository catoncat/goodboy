# A1: bidirectional joins over sample vectors

This single-threaded C++17 solver stores the first representative of each 12-value vector in increasing prefix length. It enumerates up to seven bytes and infers partners from residuals, divisors at the largest target magnitude, or extrema bounds with disjoint uncovered-point masks. For nonnegative targets it also tries outer absolute value, enumerating eight sign assignments at three high-signal coordinates and checking full vectors. Extrema track positive and negative matches and violations of the negative bound. Difficult tasks extend to eight bytes and strip small outer operators. Ties favor outer absolute value. An inner absolute value with only negative-side evidence may be replaced by negation.

Attempts include insertions with duplicates, residual and sign lookups, indexed pair checks and sign replacements. Index creation, collisions and individual coordinates are excluded. Batches can slightly exceed the soft 1.3 million budget. Inputs exceeding magnitude 64 or targets exceeding one billion trigger abstention. On development task 21, sample equivalence merged x+1+y² with its zero-clipped form.

| Version | Pass / wrong / abstain | Change |
| --- | --- | --- |
| v1 | 57/4/3 | Bidirectional joins |
| v2 | 57/6/1 | v1 at depth 8 |
| v3 | 61/3/0 | Absolute projections and masks |
| v4 | 61/3/0 | v3 at depth 8 |
| v5 | 63/1/0 | Absolute products, signs and mask deduplication |
| v6 and frozen | 63/1/0 | Adaptive expansion and stricter budget checks |

A second development set of 128 programs of length 10–19 used 12 samples and 40 checks. V5 scored 96/20/12 and the frozen version 101/19/8 at about 1.72 ms CPU/task. Development averaged 28,681.6 attempts. Sixteen identical batches totaling 1,024 tasks used 0.45 s CPU and peak RSS 3,670,016 bytes. Originals used `dev.in`, `dev/`, `work/` and suffixes `.out`, `.time`, `.log`, `.probe`, `.ptime`, `.plog`. Build v2 and v4 with `-DDEPTH=8` from v1 and v3.

The commands below refer to the original development workspace.

```sh
nice -n 15 cc -O2 judge.c -o judge
nice -n 15 sh run.sh replay
nice -n 15 sh work/test.sh replay
nice -n 15 /usr/bin/time -l ./solve < work/repeat.in > work/replay.repeat
shasum -a 256 solve.*
```
