# gp_f

Rebuild from all observations in alternating oldest and newest order. Fit an intercept, axes and at most two nonlinear terms row by row modulo 2^32. Maintain a particular solution and free directions. Choose the pivot with the fewest factors of two, remove that power, invert the odd part and keep undetermined high bits. Also try two affine fits split by comparisons or masks. Share identical nodes and prefer fewer nodes and smaller constants. An unmatched case yields no proposal. The host proves domain equivalence.

One extra term passed 5/7, missing piecewise slopes and double periods. Independent branches and pairs from up to 44 terms reached 7/7. Sum and product periods and masks reached 10/10. Each case started at five points, added first counterexamples and verified 256 points. All proposed graphs matched observations across 600 batches of 1–4 axes. The slowest 96-row group averaged about 0.35 ms over 50 runs including sample checks. Timing is indicative. Local storage stays well below 4 MB without heap allocation.

Single-axis divisors reach 64 and sum and product divisors reach 16. Arbitrary nested control flow is excluded. Sparse observations may admit multiple formulas.

```sh
bin=$(mktemp)
cc -std=c11 -O2 -Wall -Wextra -Werror -I../../../../compiler check.c -o "$bin"
"$bin"
rm "$bin"
```
