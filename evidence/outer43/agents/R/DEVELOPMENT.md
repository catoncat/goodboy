# Development checks

1. Single-step traces showed constant vectors mask transfers and single-column perturbations can miss products. This motivated pair coverage.
2. Initial permutation 192873 scored 24, 24, 18 and 22. Additional traces for world 2, action 0 at (6,4,2,0,2,2) showed first output 5 against 0. The final piecewise bin incorrectly used column 4. World 3 failed similarly.
3. When one column is fixed over seven rows, two other columns may accidentally be affine. Of 420 world-independent checks the original design had 4 collisions. Permutation 17 had 0. This design change alone solved 24 in every group.
4. Add quadratic fits, residual tables, targeted challenges and examples outside the language. Run `nice -n 15 python3 -B experiments.py` and `nice -n 15 python3 -B check.py`. See `results.txt` and `checks.txt` respectively. The latter checks snapshot immutability, budgets, explanation length and reverse-search ablation.
