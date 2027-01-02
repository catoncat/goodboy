# Local laws for reverse search

The budget cannot cover all 117649 states. Reusable equations may depend on few variables, have low degree or simplify when one coordinate is fixed. The program selects explanations per action and output without a world classifier or preset routes.

## Discovery and refutation

Spend 49+2 probes per action. Six directions in the plane modulo 7 with independently relabeled columns cover all 49 combinations of every pair. Within each fixed level of one column, all others cover seven values. Test unary tables and affine expressions. Then fit per-level source, slope and offset, preferring branch reuse. Try quadratics, binary output tables and binary displacement tables next. Two extra rows resolve some ambiguity. Every pair perfectly interpolates the first 49 rows, so task starts and additional probes eliminate further candidates.

In public case 3, action 0 leaves (2,1,2,5,0,2) unchanged but maps (6,1,4,6,1,5) to (5,1,4,6,1,6), refuting identity for output 0. When column 3 is 0, 1 or 2 the first output adds two to input 0. Otherwise it copies input 5. Output 5 is fitted separately. Three-column enumeration suffices for reverse lookup, preserving all preimages.

Search expands the smaller side. Broad actions try inverse permutations, matrix inversion or joined local constraints. Unknown actions use forward probes. Replay contradictions remove the action model for a retry. On failure, real probes retain candidates by matching coordinates. Preimage joins have a width cap. Budget exhaustion may lead to a route without full verification. The search is incomplete.

## Local checks

Run `nice -n 10 python3 -B ablate.py`. Counts are out of 24 tasks. The last column includes one discovery pass. See `results.txt` for CPU seconds, snapshot bytes and probes.

| Case | Queue | Cold relearning | Matched | No reverse | Matched probes |
|---|---:|---:|---:|---:|---:|
|0|1|24|24|17|418|
|1|0|24|24|18|435|
|2|1|24|24|23|399|
|3|12|24|24|24|362|
|4 Dense affine|0|24|24|5|430|
|5 Random table shift|11|24|24|24|715|
|6 Nonlinear cycle|0|24|24|5|410|
|7 Global cubic|8|19|23|23|3937|

Both public conditions scored 96/96. Reuse reduced 25074 probes to 1614. Cold budgets allowed identical relearning. Disabling inverse search still permits recovery with real probes. Case 7 may benefit only from saved probes. Cases 4–7 are internal development stress tests. Independent evaluation worlds were withheld.
