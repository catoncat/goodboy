# C1: observation-constrained bidirectional search

Frozen `solve.cpp` SHA-256 is `51ee4d2ec3765f5a351510982108dd2d794d3b96e02c18c2c1a8f34044790883`. Each subtree has a 12-value vector and a short witness. Root inversion uses linear hashes and full checks for addition and subtraction, free zero coordinates for products, and disjoint uncovered sets for extrema. Absolute values permit pointwise sign reversal. Arithmetic roots first test three coordinates. Under an absolute extremum, classify each observation by negative boundary, interior, positive boundary or exterior. An interior point forces its partner onto the negative boundary. Negation costs one unary operation and nested absolute values incur a small penalty. Difficult tasks try shallow shells or an extra layer.

| Development version | Pass | Wrong | Unsolved |
| --- | ---: | ---: | ---: |
| b1 enumeration and root joins | 57 | 6 | 1 |
| b2 absolute inversion and shallow shells | 60 | 4 | 0 |
| b3 negation cost and selection | 62 | 2 | 0 |
| b4 piecewise bounds under absolute value | 63 | 1 | 0 |
| b5 frozen | 63 | 1 | 0 |

Development task 21 cannot distinguish a formula from its lower clipping at zero. On 128 additional development tasks b4 → b5 changed 97/26/5 to 99/27/2. One batch took about 0.02 s user CPU and 5 MiB peak RSS. Mean attempts were 49,337, including vector generation, inverse arithmetic queries, actual wildcard and magnitude probes, extrema pairs and partition classifications. Collisions and empty-mask scans are excluded. Equivalent observations can hide different functions. Coordinates beyond ±28 or target magnitudes above 1.5 billion cause abstention.

Inputs were `dev.in` and `dev/`. Solver versions, outputs and generated data used `work/`. Score symbols +, ? and − indicate pass, wrong and unresolved respectively.

The commands below refer to the original development workspace.

```sh
nice -n 15 cc -O2 judge.c -o work/judge
nice -n 15 c++ -O3 -std=c++17 solve.cpp -lm -o work/run
nice -n 15 python3 work/score.py repeat > work/repeat.log
nice -n 15 python3 work/stress.py > work/repeat.synth
shasum -a 256 solve.cpp
```
