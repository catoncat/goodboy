# Turning verified subtrees into future operands

Only the course and development tasks informed tuning. Held-out tasks were unavailable.

| Group | Correct | Wrong | Abstain | Attempts | Query CPU µs |
|---|---:|---:|---:|---:|---:|
| Course |97|1|2|198119|12002|
| Cold |84|2|6|428101|33469|
| Learned |86|1|5|304409|21602|

Task 30 changed from abstention to correct and 67 from wrong to correct. No prior success was lost. Both reused x+y² with addition or multiplication under absolute value. On task 67 the cold answer used absolute value on one factor and the 12 samples hid the difference. Task 49 remained wrong and 24–28 exhausted the budget.

Extract length 4–23 subtrees from verified solutions. Normalize variable orientation by first occurrence. Entire solutions score 3 and each subtree occurrence 2. Stop adding after 560 entries. Promote the top 64 by cumulative score divided by length. Others can return later. State costs 20164 bytes. Deduplicate by values in both orientations. For nonnegative targets, first try composite operations wrapped in absolute value on the first 16 promoted columns. Expand short expressions in layers. Find partners with inverse sums and differences, quotients, zero-factor trials and extremum coverage bitsets.

The limit is 16000 per task. Each seed and complete candidate evaluation costs 1, including memory and early failures. Retain `k_try` and `k_demand` accounting. Charge 1 per joint magnitude and divisibility classification, bitset lookup or quotient lookup. Add hit construction and 1 per column for variable absolute-value coverage scoring.

Versioned h, csv and log files remain in records. Base scored 65. replay expanded directly and dropped 65 to 64. grouped tied at 75. indexed fell from 79 to 78. lifted wrapped in absolute value and rose from 79 to 82. fast broadened search but lost learned cases. final tightened the coverage threshold and priority width. final and repeat agree row by row except timing.

Run `shasum -a 256 -c freeze.sha256` and `nice -n 15 python3 -B practice.py > results.csv`. Save the course snapshot and evaluate both development conditions in separate read-only processes.
