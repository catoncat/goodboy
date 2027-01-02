# Learning operands from verified programs

The frozen version gained 3 solves on 92 development tasks without losing any. These tasks informed strategy selection.

| Stage | Correct | Wrong | Abstain | Attempts | Query CPU µs |
|---|---:|---:|---:|---:|---:|
| Course |96|1|3|117328|9796|
| Cold |83|2|7|273010|20109|
| Learned |86|1|5|219577|20352|

Attempts fell by 19.6% with little CPU change. Task 30 combined learned operands under absolute value. Task 50 subtracted the smaller of two branches from the larger. Both had been skipped. Task 67's product changed sign outside the sample. Experience reordered factors and found the absolute value of the whole product first. Task 49 still missed a zero clamp. Tasks 24–28 exhausted the budget.

Extract subtrees only after validation. Rename variables by first appearance, reward frequency and penalize length. The table stops admitting entries at 480. It held 127 in a 48004-byte snapshot. Fragments longer than 9 seen only once remain dormant. Both states share search. Experience supplies columns in both orientations and short programs with rebindable variables. Deduplicate by 12-point values. Addition and subtraction look up residuals. Extremes match complementary bound and equality bitmaps. Products use nonzero target rows to infer factors. Under an absolute extremum, at least one branch matches target magnitude on half the rows. Try the first such pivot early.

The cap is 16000. Charge one for inputs, each `k_try` construction and evaluation including memory and final verification, coordinate bound classification, divisibility filtering and magnitude scoring. Each of the three `k_demand` residuals, bitmap lookups and factor lookups counts separately. Add verification on hits. Updates parse only validated expressions.

See versioned h, csv and log files in work/. Base scored 65. Delayed experience in v1 gave 78/78. Broad early expansion in v2 gave 78/76. Limited transfer and sign handling in v3 gave 81/82. A larger neighborhood in v4 regressed to 81/80. Earlier magnitude pivots raised learned v7–v8 from 84 to 86. The v9 length threshold of 7 lowered course passes to 93. Restoring 9 in v10 recovered 96. The development judge checked ambiguity. The strategy has no task IDs or preloaded answers.

Replay with `shasum -a 256 -c freeze.sha256` and `nice -n 15 python3 -B practice.py > results.csv`. Expressions, verdicts and attempts agreed in all 284 rows across two runs. See `work/check.txt` and `work/recheck.log`.
