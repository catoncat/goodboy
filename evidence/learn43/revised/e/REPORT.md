# Learning which differences can be resolved later

The first full-grid results in failures.csv scored 83 cold and 85 learned. This independent second version ignores old solutions and even their verdicts. It uses only 12 observed rows per task, so wrong answers and abstentions supply the same kind of evidence.

| 120 development tasks | Passed | Wrong | Abstain | Attempts |
|---|---:|---:|---:|---:|
| Cold |91|2|27|790791|
| After 100 tasks |96|3|21|711565|
| Rotate votes by one |94|3|23|730620|
| Rotate by two |96|2|22|711382|
| Rotate by three |93|3|24|736584|

The same solver gained 5 passes with 10.0% fewer attempts and 1 extra error. Tasks 101, 106, 113, 152 and 197 went from abstentions to passes without losses. Course counts were 94 correct, 2 wrong and 4 skipped. In results.csv, fields are stage, stage index, expression, verdict, attempts and query CPU microseconds. Add 100 to development indices to match feedback. Query CPU totaled 21742 cold, 16371 learned and 12866 after a fresh learned restart. Answers, verdicts and attempts reproduced despite timing variation. Maximum submission length was 62 characters and attempt limit 16000.

**Scope.** The judge checked only 128 rows. Rotating by two tied the pass count and made one fewer error. This supports expanding the eliminable directions but leaves open whether learned ordering beats other equal-capacity choices. Repeated tuning requires held-out confirmation.

## Learning and solving

Treat constant, linear and quadratic polynomial terms as easy corrections. Project these six dimensions out of the target and seven candidate direction families. Award one vote to the family with highest squared residual correlation if above 0.35. The predefined algebraic features cover positive parts, maxima, absolute values and signed products. Variable exchanges share votes. A 16-byte state stores seven counts and the number of effective lessons, halving at 128. Here 75 lessons had nonzero residuals. Votes were 9, 13, 5, 5, 9, 17 and 16.

The common solver builds base columns and performs inverse pairing. Then add up to four directions with at least three votes in descending order. Linear elimination modulo 1000003 encodes each column as basis coefficients and residual coordinates. Search sum and difference partners by residual coordinates alone, reconstruct small integer coefficients and verify the full program on all twelve rows using original int64 arithmetic. Modular arithmetic is only an index. This can join fragments differing from the target by several terms at once. Retain up to three compatible partners per bucket and cap total absolute coefficient magnitude at 14. Skip heavily branched forms combined with long corrections.

Charge one each for seeds, candidate column evaluation, inverse queries, mask classification and pairwise coverage. Also charge for each basis evaluation, column projection, residual lookup, hit decoding and complete re-evaluation. Hash management and scalar arithmetic are free. Updates compute fixed-dimensional correlations only.

## Failures and replay

Task 120 predicted 2 at (−1,5) against −6. Task 146 predicted 25 at (14,−12) against 21. New error 157 gave −11 at (−11,1) against 11. Extra dimensions can admit spurious solutions. Early a used operation frequency for 85→86. Limits of 8, 9 and 10 dimensions in c8, c9 and c yielded 92, 95 and 96 learned solves. Raising to 11 in e still scored 96 but errors reached 5. h blocked some repeated partners, reducing both scores. Final i keeps repeats and filters only combined branch and correction complexity. See versioned CSVs, sources and timings under work. Variant b diagnoses fixed expansion only.

    shasum -a 256 -c freeze.sha256
    nice -n 15 python3 -B practice.py > results.csv
    nice -n 15 python3 -B -c 'exec(open("work/control.py").read())' > controls.csv
