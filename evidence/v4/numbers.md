# Five numeric tasks in Goodboy 0.4

[Sieve](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/fighters/goodboy/jobs/sieve.boy), [trees](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/fighters/goodboy/jobs/trees.boy), [nbody](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/fighters/goodboy/jobs/nbody.boy), [matrix](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/fighters/goodboy/jobs/matrix.boy) and [life](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/fighters/goodboy/jobs/life.boy) use checked syntax. Matrix and grid operations reuse library routines via [two dimension-checked interfaces](../../stdlib/bind_numbers.c). Matrix supports rectangular inputs and identical operands, returning independent storage. Grid updates in place with caller-supplied birth and survival rules. Entry code contains all randomness, parameters, checksums and full tree, sieve and orbital calculations.

## Sieve representation

The old sieve considered every odd number. Primes above 3 belong to residue classes 6k ± 1. Excluding multiples of 3 reduces storage from one slot per two integers to one per three. Integer division p / 3 maps both classes to consecutive indices. Starting at each prime's square, mark two progressions of multiples in strides of 6p, or 2p array slots. The inner loop avoids trial division by 3.

The early control used the same 0.3 compiler and a checked odd-only sieve with the same marking and sequential reduction. Both prototypes shared helpers and printed on overflow before panic existed. Only valid values were measured. First verify seed 0 at every bound from 0 through 10,000. Then randomize three programs across 24 seeds per size for nine rounds. Report median warm request time after discarding round one.

| Sieve n | 0.3 original, µs | Checked odd sieve, µs | Checked 6k ± 1, µs |
|---|---:|---:|---:|
| 32,769 | 122.97 | 92.72 | 60.40 |
| 231,113 | 889.00 | 726.09 | 446.86 |
| 1,000,000 | 2,820.34 | 2,488.93 | 1,600.67 |
| 1,178,237 | 3,647.15 | 3,402.59 | 2,081.09 |

Trees retain all nodes and the long-lived tree. Only subtree sums are needed after both children finish. Reverse traversal stores results directly in nodes without recursion. The orbital simulation updates a body's position immediately after its interactions for the step, preserving double precision and summation order.

## Five-task comparison

Two independent short runs used Apple M4, macOS and Apple Clang. The same development 0.4 toolchain compiled both 0.3 and 0.4 sources as five-task release programs. Nine batches per size alternated execution order with 12 new seeds each, including pipe round trips. All 1,080 pairs agreed in each run. After warm-up, speedups take the median of eight old/new time ratios. Ratios of column medians differ.

| Task and size | Old first, µs | New first, µs | First speedup | Repeat speedup |
|---|---:|---:|---:|---:|
| sieve 1000000 | 6290.33 | 3028.74 | 1.984× | 1.830× |
| trees 14 4 | 1776.72 | 970.40 | 1.932× | 2.041× |
| nbody 20000 | 7032.80 | 5568.55 | 1.179× | 1.307× |
| matrix 120 | 1024.02 | 922.95 | 1.186× | 1.148× |
| life 128 20 | 218.14 | 147.02 | 1.285× | 1.414× |
| sieve 271827 | 1564.21 | 725.70 | 2.135× | 2.396× |
| trees 15 3 | 2266.03 | 1134.01 | 1.951× | 1.495× |
| nbody 9391 | 3176.84 | 2437.06 | 1.312× | 1.209× |
| matrix 91 | 391.52 | 429.93 | 0.966× | 1.261× |
| life 139 11 | 2174.73 | 1863.22 | 1.127× | 0.998× |

Concurrent builds and tests varied absolute times. Sieve and trees improved at multiple sizes in both runs. Matrix 91 and life 139 11 regressed, preventing a general claim. This comparison neither predicts scores nor isolates each compiler change.

## Verification and reproduction

The [test script](../../tests/v4_numbers.py) checked 670 answers per mode, including 120 archived full-size inputs, 40 alternative sizes and 510 fresh upstream Python answers. Nbody accepts the official final integer tolerance of 1. An independent Python version deferred every position update until all pair interactions finished. All 35 state variables and energy at the ends of 32 trajectories matched bitwise in both modes.

The two library interfaces also covered rectangular matrices, zero dimensions, aliases, four dimension errors and two type errors. Four task size overflows failed as expected. Two deliberate sieve errors triggered Boolean type and bounds diagnostics.

Run from the research tree. UPSTREAM contains engine/oracle.py and OLD_JOBS points to frozen 0.3 jobs. Use --api-only for interfaces alone.

```sh
lab=$(mktemp -d)
sh tools/kit04-dev.sh "$lab" numbers
python3 -B tests/v4_numbers.py "$lab/goodboy" --upstream "$UPSTREAM"
python3 -B tests/v4_numbers.py "$lab/goodboy" --probe "$OLD_JOBS"
```
