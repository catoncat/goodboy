# gp_k

Fit affine and quadratic u32 expressions from GbFacts. Project onto coprime small integer directions, products and bit operations. Add equations from both ends of sorted projections and use the first contradiction to narrow candidate splits. Try thresholds or single equalities with independent fits on each side, plus integer division and remainders for nonnegative projections. Share nodes and minimize node count and coefficient magnitude. All arrays are fixed size.

Two-dimensional weights reach 6. Three- and four-dimensional linear directions use 0 and ±1. Divisors reach 32. Setting free variables to zero can miss solutions. The host must verify the full domain.

```sh
bin=$(mktemp)
cc -std=c11 -O2 -Wall -Wextra -Werror -I../../../../compiler check.c -o "$bin"
"$bin"
rm "$bin"
```

Adding the first counterexample and neighbors for up to 12 rounds verified all 13 hand-built cases. The separate corner baseline passed 3. A four-dimensional 96-row binary case averaged about 0.15 ms locally. Of 150 irregular batches, 48 returned proposals matching all known samples.

Registering corner and gp_k in the staged compiler and building the kit serially produced a 16-node solution for `2x+3y<54` on a 48×48 domain. Three revisions used 15 samples, passed 2304/2304 points and built and ran successfully.
