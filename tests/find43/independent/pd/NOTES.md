# gp_d

Include `gp_d.h` after `contract.h`. Each round rebuilds expression columns from observations and scores node count, literal bits and branch cost. The host checks traps, full-domain equivalence and out-of-domain fallback.

Subtract the first row to remove the intercept. Work modulo 2^32, pivot on the fewest factors of two and invert only the odd part. Try linear, quadratic, remainder, quotient, bitwise and conditional columns. A coplanarity determinant filters column pairs. Piecewise models fit coefficients independently. Bounded search returns 0 if no candidate fits.

The initial 5/15 rose to 12 with piecewise fits, pairs and modular projections, then 14 with reversed comparisons and two thresholds. Bivariate modular projections and sum splits reached 16/17 on the extension. Case 14's nested arithmetic XOR caused abstention after 13 observations.

```sh
bin=$(mktemp)
cc -std=c11 -O2 -Wall -Wextra -Werror -I../../../../compiler check.c -o "$bin"
"$bin"
rm "$bin"
```

Fifty local proposals averaged about 183 µs CPU and peaked at 384 µs. The 310296-byte context uses additional stack matrices and temporary nodes with no heap. Of 400 mixed batches across 1–4 dimensions and 1–96 rows, 274 returned candidates passing structure and sample checks. Timing has no worst-case guarantee.
