# B1: linear projections and magnitude joins

Frozen `solve.cpp` SHA-256 is `b87296976494c07d28c99a419342b493cfacdb49e219422f8c637259c78cbc8e`. Keep one lowest-cost witness per 12-dimensional vector. Negation expands as `-0` with unary cost. Modular linear projections index additive complements modulo 2³², followed by full checks. Multiplication filters by divisibility, leaves zero coordinates free and indexes absolute quotients on nonzero coordinates. Extrema combine equality masks after one-sided checks. Absolute value compares magnitudes without enumerating signs. A zero floor is preferred for pure arithmetic positive on all 12 rows, risking incorrect extrapolation.

Attempts count insertions including duplicates, additive lookups, valid quotient lookups, free-coordinate pair checks, extrema mask probes and added floors. Collisions and rejected divisors are excluded. Search is incomplete.

Development pass/wrong/unsolved counts progressed from base 37/2/25 to size9 55/2/7, join 58/6/0, fold 62/2/0, neg 63/1/0 and final 64/0/0. Mean attempts were 52,905.5. Ten warm batches totaling 640 tasks used 0.22 s user CPU and about 11.2 MiB peak RSS. The workspace stored version records under `work/`, plus `judge.log` and `batch.time`.

On another 96 generated development tasks with 117 probes, neg scored 73/20/3, broad clipping 72/21/3 and arithmetic-only clipping 73/20/3. Data used `novel.in`, `novel.key`, `*.syn` and `*.stime`. The perfect first score does not establish generalization.

The commands below refer to the original development workspace.

```sh
nice -n 15 sh -c '
set -e
c++ -O3 -std=c++17 solve.cpp -lm -o work/solve
cc -O2 judge.c -o judge
work/solve < dev.in > work/replay.out
i=0
while read -r p n; do i=$((i+1)); ./judge "$p" < dev/$i.txt; done < work/replay.out
work/solve < work/novel.in > work/replay.syn
python3 work/novel.py replay
'
```
