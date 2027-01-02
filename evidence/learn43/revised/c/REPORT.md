# Allocating search with course statistics

The 96-byte state contains only 8×3 counters. The three flags test whether the output crosses zero, whether its sum of squares exceeds five times the input measure and whether at least three rows match an input or zero. For each class, count roots of validated answers of length at least five as products, extrema or other. Failed tasks have no reliable label. Short answers offer little evidence for deeper search. Counts never decay and can inherit solver bias. No expressions, samples, order or pointers are saved.

The common enumerator first handles base columns, two layers of combinations, magnitude shifts and balanced binary combinations. It uses inverse sums and differences, divisibility and extremum coverage. If a class has at least four examples and at least half have other roots, prioritize new products in inverse sums and differences, skipping later product and extremum matches. Insufficient evidence preserves general search. Column construction, joint filtering per column, inverse lookup and extra partner checks each cost one under the core convention. Classification uses target properties without extra columns. Cap 16000.

| 120 development cases | Passed | Wrong | Abstain | Attempts |
|---|---:|---:|---:|---:|
| First full-grid feedback, both states |83|1|36|See failures.csv|
| New cold |97|1|22|872052|
| Always prioritize sums and differences |95|1|24|884843|
| New learned |98|1|21|874675|

The course yielded 96 correct, 1 wrong and 3 abstentions. Most improvement came from search. Learning added only task 143. Cold exhausted the budget. Learned found `+*-ayxyn-yx0` in 13084 attempts. Forced routing solved it too but lost 122, 166 and 202. Attempts rose 0.30%. Task 120 still gave −9 at (−5,26) against −11. Previously verified answers allow pointwise comparisons where available. Other gains cover only 128 points and known counterexamples. The sealed exam remained unavailable.

See work for counterexamples and replay. one learned correlation ranking from swapped-coordinate negatives and fell from 86 to 80. seven routed additional classes and dropped 95 to 90. nine inserted extra columns early, recovering 143 but failing 215. Final search finishes the common layer first. ten and final matched each answer, count and verdict. always is the forced branch. The original practice interface reproduced the total. CSV fields are stage, task, expression, verdict, attempts and CPU microseconds.

```sh
shasum -a 256 -c freeze.sha256
nice -n 15 python3 -B practice.py > work/repeat.csv
nice -n 15 cc -O3 -std=c11 work/compare.c -o compare
nice -n 15 sh work/test.sh repeat_grid
```
