# gp_a

Include `gp_a.h` after `contract.h`. Each round rebuilds short expression columns from all observations, testing the newest counterexample first. Fit sample differences modulo 2³² using pivots with the fewest factors of two and inverting only odd parts. Try single columns, sparse pairs, linear and quadratic combinations and independent linear branches. Prefer fewer nodes. The search caps columns at 768 and pairs at 2900. Main stack arrays use about 303 KiB with no heap allocation. Fingerprint collisions and limits can miss solutions. The host verifies the domain and source traps.

The initial version passed 4 of 10. Slope and periodic failures motivated branches, pairs, composed columns and XOR offsets. A 96-point set changing only at the end motivated earlier counterexample checks, reducing the 100-run mean from 1.44 to 0.32 ms.

```sh
bin=$(mktemp)
cc -std=c11 -O2 -Wall -Wextra -Werror -I../../../../compiler check.c -o "$bin"
"$bin"
rm "$bin"
```

Cases 0–11 started at six samples and added the first counterexample each round until exhaustive verification. Cases 12–13 abstained on 96-point stress tests. Checks covered known values, node order, reachability and divisors. UBSan reported no errors. One local -O2 replay peaked at 337 µs, without a hard bound.
