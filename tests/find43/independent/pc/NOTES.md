# gp_c

Include `gp_c.h` after `contract.h` and call `gp_c(f,g)` with empty g. Each round rebuilds and merges columns by observation vector. Counterexamples separate previous matches. Differences remove the intercept. Elimination uses 32-bit wrapping pivots with the fewest factors of two. Addition, subtraction or XOR can recover a second column. Other candidates infer masks or small moduli or use up to three predicate regions. Prefer short shared expressions. Limited dictionaries and partitions may yield no answer. The host handles full-domain verification, traps and outside calls.

```sh
bin=$(mktemp)
cc -std=c11 -O2 -Wall -Wextra -Werror -I../../../../compiler check.c -o "$bin"
"$bin"
rm "$bin"
```

Test 12 functions with three sets of six initial samples each. Add one counterexample per round and verify 1235 points. Output columns give successful node counts or zero on failure. The initial 18/36 exposed piecewise and composed-remainder failures. Predicate regions, composed remainders and first-point phase inference reached 36/36. The final 77 proposals averaged 82 µs CPU.

Another 320 batches with 1–4 arguments checked graphs and sample consistency. On 96 random-output rows, group means dropped from 1.05–2.37 to 0.40–0.60 ms after prefix filtering and short hashes. The local peak was 0.79 ms. These are measurements only. Columns and indices use about 640 KB plus fixed stack space.
