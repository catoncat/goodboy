# Unique identification with 24 probes

On the internal holdout, the frozen version certified **2,477 / 2,521 (98.25%)** compared with **981 / 2,521 (38.91%)** for the initial fixed array. External results are excluded.

## Test

A function with fewer than four relevant bits can ignore the extra bits in a four-bit superset. The independent judge tests all 70 sets. Conflicting readings at a shared projection eliminate a set. Any unobserved cell in a surviving table admits an alternative. Once all surviving tables have 16 entries, uniqueness requires agreement over all 256 inputs. Only the query history is used.

## Revisions

1. Twelve rows from quadratic residues modulo 11 and their complements give 24 rows. The first 12 covered all 8 cells of every triple and 11 of every quadruple. The full array covered all 16 cells of each quadruple. Using every row still scored 0/180 on held-out four-switch singleton cases because different projections could yield different complete functions.
2. Keep the first 12 rows and continue the array for constant readings. Otherwise maintain a 70-bit mask of compatible supports. Group known candidate predictions and use empirical reading frequencies for unknowns. Reward expected elimination and fresh cells. Fill the sole surviving table directly.
3. Lower dimensions can have multiple correct supports. Continue covering arrays for singletons. For two switches form four projection groups of six rows each, with three ones per remaining column. Forbid equal or complementary columns so every pair covers all combinations. Binomial coefficients count available completions for each column prefix. For three switches, fill missing values on other columns together within each projected setting.
4. When several triples survive, reward probes filling multiple groups. After probe 16 give extra weight to quadruples with no spare probes. Deterministic order resolves ties. Only observation-independent combinatorial tables persist.

## Experiments

- `baseline.log` records early tests. Rows in `ablation.log` start with fixed prefix length and early/late fresh-cell weights, then total and per-category failures. On the same 841 tasks, prefixes 8, 10, 11 and 12 gave 61, 25, 22 and 16 failures.
- On a separate 1,261 tasks in `tuning.log`, the original 12-row policy failed 38 times. Step 4 with unchanged weights cut that to 26. Weights 0.20 and 0.30 gave 22. Category order was unchanged. The final compatibility check was simplified equivalently.
- `validation.log` uses new seed 731999. One constant case and 14 categories of 180 each include random, Boolean, sparse single- and multi-point, parity, threshold, multiplexer and skewed tables. Effective support can shrink. Artificial equal weights and duplicates are allowed. The judge enforces range, uniqueness and budget.
- Exhaustive single-point tests for two, three and four switches scored 112/112, 448/448 and 918/1120. Parity scored 28/28, 56/56 and 70/70. In all 202 four-switch failures the first exceptional reading appeared at probe 16 or later. At probe 24, 23 quadruples can still explain that single observation. There is no universal guarantee.

Local import CPU was 3.66 ms with about 16.3 MB peak memory after import. Average holdout CPU was 0.80 ms per problem including local ask and excluding the judge. Single-process low-priority development used an estimated 20 CPU seconds. Only `policy.py` is needed for evaluation.

Run in the output directory. Timings depend on the machine.

```sh
shasum -a 256 -c freeze.sha256
nice -n 10 python3 -B dev.py 180 731999 initial policy
nice -n 10 python3 -B sweep.py
nice -n 10 python3 -B experiments/ab.py
nice -n 10 python3 -B experiments/tune.py
```
