# gp_e

Include `gp_e.h` after `contract.h`. Refit from all observations each round without persistent state. Columns represent variables, products, bit operations, quotients and remainders. Choose difference-matrix pivots by lowest set bit and solve with u32 wraparound. Try split fits on derived columns and infer modular phase from the first point. Share common expressions, favor fewer reachable nodes and smaller constants, and abstain if nothing fits. Storage uses fixed stack arrays. The host checks unseen inputs and source traps.

```sh
bin=$(mktemp)
cc -std=c11 -O2 -Wall -Wextra -Werror -I../../../../compiler check.c -o "$bin"
"$bin"
rm "$bin"
```

Start each case with five points, check samples and add the first domain counterexample per round. The initial 5/14 reached 14/14 with derived conditions, composed transforms and quadratics. All four extension cases initially failed. Shared periods, shifted XOR, bivariate remainders and parity conditions reached 18/18. Final local CPU averaged 35.1 µs, peaking at 158 µs. These development measurements give no blind or worst-case bound. Nested branches, large periods and mixed higher degrees can cause abstention.
