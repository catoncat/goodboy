# Choosing input transformations to expand

Revision a13 was frozen. First-pass verification across all 3249 points gave 82/120 both cold and learned, gaining 109 but losing 129. The new development check has only 128 points per task.

| Condition | Correct | Wrong | Abstain | Attempts | Query CPU µs |
|---|---:|---:|---:|---:|---:|
| 100-task course |94|1|5|265791|20018|
| Cold |100|1|19|749796|50761|
| Ranking only |101|1|18|749154|48075|
| Ranking and expansion |102|1|17|755560|53785|

Updates ignore answers, verdicts and IDs. For every problem, including failures, compute centered correlations between one-step transformations of two variables and responses. For each class take the largest squared correlation across orientations, round to an integer percentage, square again and accumulate. The 132-byte state contains counts only. At a mean of 500 or less stop assigning extra expansion to a coordinate. Updating computes 22 projections without search. Prioritize the top 14 coordinates for pairing, absolute value, squares and shifts. Two qualifying coordinates may also fold after shifting sums or differences. Search for large partners of small expressions first and complete other pairs later. Cold search follows the same process using generation order for ties.

Ranking found multiplication earlier on task 162. Task 146 benefited from shifted folding. Both had been skipped, with no regressions. The cost was 5764 extra attempts and no demonstrated speedup. Task 120 still predicts −9 at (−5,26) against −11, the earlier full-grid counterexample. a1 and a2 tied across conditions. a9 fell from 98 to 97, illustrating potential harm from ranking. rankonly disables extra expansion. The two-task gain is small and development-selected.

Cap 16000. Charge one for inputs, `k_try` construction and evaluation, coordinate scoring, bound classification and divisibility filters. Count each `k_demand` residual, bitmap lookup and factor bucket lookup separately, plus hit verification. Every query uses only 12 rows.

Replay with `shasum -a 256 -c freeze.sha256` and `nice -n 15 python3 -B practice.py > results.csv`. The first five columns of all 340 rows matched a13. The versioned h, csv and log files and original failures.csv remain. Development scripts play no part in formal queries.
