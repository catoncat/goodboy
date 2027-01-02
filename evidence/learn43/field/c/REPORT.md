# Learning inverse partners from successful subexpressions

Of 100 course tasks, 95 passed, 1 was wrong and 4 were skipped. The 92 development tasks are separate from the held-out test.

| Strategy | Correct | Wrong | Abstain | Attempts |
|---|---:|---:|---:|---:|
| Original |65|7|20|528101|
| Frozen cold |81|4|7|269151|
| Fragments only |81|4|7|269131|
| Relations only |84|1|7|280664|
| Frozen learned |87|0|5|237149|

Normalize verified trees under variable exchange and give each fragment one vote per task. Internal fragments score 3 and entire expressions 1. Activation requires 3. Stop taking new entries at 512. The actual 150 entries used a 53252-byte snapshot. Base search deduplicates values and uses inverse addition and subtraction, divisibility pairing and rowwise extrema coverage. High-scoring operands transfer with supported relations. For absolute differences, for example, use the largest-magnitude target row to derive two signed partners, query the index and verify all rows. Code supplies inverses. Experience selects relations and operands.

v1 scored 78 in both conditions. v2 formed a Cartesian product, gaining and losing 4 each while learned attempts grew to 766454. Projection lookup in v3 reached 84. Coverage ordering and caps in v4 and v5 gave 85 and 86. Positive-part relations in v6 reached 87. Final accounting includes skipped projection-chain candidates. Ablations remove relations or fragments from one snapshot. Task 67 applied absolute value to only one side of a product when cold, giving −12 at (−3,1) instead of 12. Learning wrapped the whole product. Tasks 10, 30, 34, 49, 50 and 67 passed with no regressions. Tasks 24–28 exhausted the budget. Finite observations can still misidentify branches. These are tuned development results.

Charge one each for column construction and evaluation, joint filtering, partner lookup and extra partner checks. Base functions retain original charges. Index insertion and deduplication are free. Cap 16000. Two runs reproduced every answer, verdict and count. Learned queries took 27 and 19 ms against roughly 20 ms cold. CPU speedup is unproven.

Run `nice -n 15 python3 -B practice.py`, then `nice -n 15 python3 -B work/ablate.py`. Versioned h, csv and log files under work preserve the raw results. See final and replay for frozen checks.
