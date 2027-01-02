# Stress-testing a ranking with equivalent rewrites

From the root set REPAIR to this directory and OUT to a new directory. Use a built Goodboy kit, `tools/experience43/questions` and the Python 3 standard library.

```sh
(cd "$REPAIR/v1" && shasum -a 256 -c FROZEN.sha256)
python3 -B "$REPAIR/v1/evolution.py" . "$OUT"
python3 -B "$REPAIR/ablate.py" . "$OUT"
```

This development comparison uses previously seen courses and exams. Goodboy runs the solver and six new orderings. Python proposes and proves edits, aggregates training and schedules controls. Compile `v1/route_order.boy` with the original `queue.boy` and external Rows, then call `route_order(w,3u)`.

## State labels and behavior

Order 68 favors positions with many self-loops. Redirect one original transition to a new state borrowing any row's successors. Target the two preferred counterexample candidates, then enumerate actions and borrowed rows. Close the paired state graph under synchronized actions to check that every original start and specified goal agree on all finite words. The new state has no target obligation. Preserve a witness for every failed reachability check. This strong condition can fail even with the same shortest answer.

Of 5,726 proposals across 100 cases, 243 passed and 92 tasks admitted an edit. First counterexamples changed in 60 tasks and full counterexample traces in 63. Retain the first certified edit changing the first counterexample, otherwise the first certified edit. Exercise 81 kept `aeaadd` but changed trace 19,0,13 to 6,14,19,0,13 and reads from 4,897 to 13,955. Independent `judge.py` confirmed identical shortest answers for all 100 pairs.

## Reconstruction and ablation

New features are the shortest distance of each isolated requirement and a bitmap of possible first actions on shortest paths. Propagate reachability bitsets for paths under 17 steps. Use state ID only as final tie-breaker. Six predefined combinations compete. The preserved reachability relation guarantees both features for original starts under this edit class only.

Relative cost alone retains 68. Minimizing counterexample changes before relative cost gives 84, which orders longer distances first then smaller first-action bitmaps. Counterexample order stayed fixed throughout training but 72 expansion counts changed as new states added branches. Minimizing total original reads without edits also selects 84. Rewrites affect relative scoring but are not uniquely necessary.

Eight candidates used 4,785,455 paired training reads plus 1,122,154 product checks. The latter omit table construction, sorting and Python scheduling. Single-run milliseconds are diagnostic only.

| 58 old tasks | Solved at 50,000 | Reads at 2 million |
|---|---:|---:|
| 68 throughout | 51 | 1,412,310 |
| 84 first, then 68 | 52 | 1,247,075 |
| 68 first, then 84 | 54 | 867,480 |
| 84 throughout | 54 | 777,193 |

Hybrids pay both observation costs. Order 84 gained C5, D14, D16, D22, D24 and lost C7, C11. The first counterexample alone cannot explain the gain. In a later controlled comparison on 100 originals, transplanting just the rewritten ordering changed reads from 282,133 to 305,245. Changing only the world gave 294,681 and both changes gave 316,980. Relabeling preserved the transplanted order and charged the source table's observation cost.

Under `data`, `discovery.csv` stores edits and witnesses, `changed.txt` rewritten cases, `paired.csv` traces, `counterfactual.csv` first-counterexample controls and `isolate.csv` the crossed comparison.
