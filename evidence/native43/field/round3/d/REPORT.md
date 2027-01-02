# D3: staged affine coverage

The 7,471-byte C11 solver and 5,687-byte D2 baseline require only observations on standard input. Goodboy derives each application function at radius 28, recompiles and compares every point of a 57 × 57 grid. The first application was used for development.

| Function | D2 calls | D3 calls | D3 attempts |
| --- | ---: | ---: | ---: |
|transfer|1|1|44720|
|dispatch|1|1|2766|
|racks|1|1|2895|
|bike_legs|2|1|2799|
|dock_moves|1|1|300|
|stock_change|1|1|173|

Both eventually passed 6/6. D2 passed 5/6 immediately and needed the counterexample (−1,0) for bike_legs. D3 passed all six on first contact. Attempts fell 6,025,325 → 53,653, counting subtree generation, joins, candidate slopes and successful coverage transitions. These operations differ in cost.

For a maximum of planes the tight intercept for slope (a,b) is min(f−ax−by). Reverse for a minimum. Dynamic programming over 12-bit sets favors short covers, few planes and small intercepts. Slopes have magnitude ≤4. Try short expressions, then zero intercepts, then intercepts of magnitude ≤4 before fallback. Convexity or concavity may fail outside the samples.

Two synthetic batches use initial toolchain sample positions and full-grid validation without feedback. Columns cover 60 homogeneous, 60 shifted and 120 mixed functions.

| Policy | Homogeneous | Shifted | Mixed |
| --- | ---: | ---: | ---: |
| Previous | 39 | 26 | 98 |
| Supports first | 50 | 43 | 96 |
| Guard through depth five | 48 | 43 | 98 |
| Staged | 50 | 43 | 98 |
| Validation baseline | 19 | 8 | 105 |
| Validation staged | 36 | 24 | 104 |

Post-freeze validation varied seed, coefficient bounds, plane count and operator weights. Total correct increased 132 → 164 but mixed trees lost one. This distribution deliberately favors the new method. Original records used `base`, `env`, `final`, `out` and `product` prefixes plus synthetic input, source, output, result and timing files.

Use a new output prefix in the original `third/` workspace. See the [common replay procedure](../../README.md) for archived evaluations.

```sh
shasum -a 256 -c SHA256
nice -n 15 cc -O3 -std=c11 solve.c -lm -o solve
TMPDIR="$PWD" nice -n 15 sh run.sh repeat repeat
nice -n 15 cc -O3 evaluate.c -o evaluate
nice -n 15 sh test solve repeat
(cd validation && nice -n 15 sh test solve repeat)
```
