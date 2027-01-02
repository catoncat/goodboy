# B2: a shared projection for arithmetic roots

With at least six nonzero targets the lookup projection excludes zero rows. Addition, subtraction and multiplication then share a linear index. Exact quotient lookup uses determined coordinates and verifies every row. Branches combine disjoint missing masks after one-sided checks. Inversion runs incrementally by depth. When a short solution exists, the final layer streams magnitude checks. The positive-sample clipping prior was removed. Sparse outputs fall back to all coordinates and can miss free factors. Attempts count generation, inverse queries and branch-mask pairs, excluding collisions and failed divisibility tests.

Two 256-task sets from `cases.py` cover arithmetic, branches, paired subtrees and outer transformations with 12 samples and 116 checks per task. Pass/wrong/unsolved counts on fresh were 195/55/6 → 197/53/6. On the post-freeze extra set they were 201/52/3 → 203/50/3 with four gains and two losses. Original development fell from 64 to 63.

On extra, user CPU fell from 0.37 to 0.32 s. Byte counts were peak RSS 12,222,464 → 8,454,144, source 6,609 → 4,168, binary 36,048 → 34,688 and data including zero initialization 16,056,320 → 10,076,160. Both link libSystem and libc++ without training files. See `*.size`, `*.libs`, `*.time`, `*.out` and `*.rows` for resource and task records.

In a fresh copy of the original `second/` workspace run the following commands.

```sh
nice -n 15 sh -c '
set -e
shasum -a 256 -c freeze.sha
shasum -a 256 -c sets.sha
cc -O2 score.c -o score
sh run.sh replay1 ../solve.cpp extra
sh run.sh replay2 solve.cpp extra
'
```
