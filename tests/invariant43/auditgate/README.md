# Auditing gate selection and training cost

Use only the 100 exercises in `tests/experience43/course.txt`, each with an equivalent training rewrite and a relabeling. No evaluation problems enter the audit.

Run `sh run.sh /path/to/repo /path/to/new-output /path/to/frozen-binary`. The repository needs `build/goodboy`. Omitting argument three skips comparison to the frozen executable. Allow about 4 MB for temporary records. The [report](report) includes that comparison.

1. Add logging to a temporary copy of the native training loop. Its 100 × 482 × 3 = 144,600 searches stayed within budget. Removing instrumentation output left a byte-for-byte match to the frozen binary.
2. Recompute six features with Python integers and costs from raw search counts. Reconstruct five score columns for 482 fixed policies and four selected IDs. Enumerate 216 product-minus expressions and 12 menu entries, including swapped duplicates. For each legal threshold choose the cheapest policy on each side with at least eight examples per side. Include a single-policy control. All five gates matched criterion, threshold, policies, cost and flip count. `contenders` includes constants and duplicates. `ties` counts optimal expression/threshold pairs, excluding within-branch ties.
3. Recalculate refinement, edit and verification reads. Recover shared observation costs from demand counts, charging a full scan and expansion once per representation and deduplicating class extraction. Training transition reads totaled 81,231 + 1,035,335 + 483,920,808 = 485,037,374. This excludes wiring inference, expression selection, sorting, target reads and other CPU work.
4. Replay five gates on all 300 inputs with the frozen binary. All 1,500 branch IDs, answers, queries, candidates and search counts matched the training branches. One local audit took 3.95 seconds with approximately 205 MB peak RSS including compilation.

| Gate | Objective | Minimum | Rewrite flips | Search changes with original branch | Relabel changes |
|---|---|---:|---:|---:|---:|
| 0 | Original reads | 235,137 | 11 | 87 | 63 |
| 1 | Original reads with zero flips | 235,137 | 0 | 87 | 63 |
| 2 | Original reads from 12 menu entries | 238,142 | 0 | 85 | 55 |
| 3 | Sum of worst reads across three forms per case with zero flips | 280,533 | 0 | 77 | 41 |
| 4 | First eliminate search changes under equivalent edits, then use objective 3 | 365,405 | 0 | 0 | 37 |

A search changes when candidate or call counts differ or a budget expires. Matching counts alone cannot guarantee identical traces. Gate 4 penalizes search changes only on equivalent rewrites, whereas fixed policy 338 checks the union of both changes (10 exercises). Gates 0 and 1 select the same original branches but read 355,710 and 297,836 cells after branching again on rewrites.

This verifies objective minima for this course, feature set and finite search space. It does not independently reimplement the solver, verify every machine read, prove every answer, exercise overrun penalties or measure generalization.
