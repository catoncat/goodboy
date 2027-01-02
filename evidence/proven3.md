# Goodboy 0.3 observations and actions for bounded ranking

2027-01-01, Apple M4, Apple Clang 21, C11, single process and thread. The kernel study includes generation, sorting, indirect access, final reduction and histogram allocation and release. It excludes communication, frontend startup and allocation of keys and indices. [Later complete-program measurements](v3/README.md) on Linux ARM64 with GCC and the upstream timer include allocation and communication.

## Compiler proofs

The [runtime](../runtime/proven_rank.h) expects sequentially generated unsigned 32-bit keys. Length and width are distinct. The frontend must prove an exclusive key bound or pass 0 or use the original checked path. Every call writes the original keys and full stable indices, supporting reverse index order on ties. The source may not alias either output during generation. Development builds can define `GOODBOY_VERIFY_PROVEN_RANK` to check every value.

1. Earlier streaming rank checked histogram eligibility and key range on every key. Hoisting these checks alone depends strongly on inlining and layout.
2. Random input and grouped duplicates can have the same length and range yet the latter repeatedly waits on one bucket. Estimate adjacent repetitions for inputs with at least 256 elements and at most as many buckets as elements, capped at 65536 buckets. Inspect the first eighth, at most 256 keys. If either rises or falls are absent, use ordinary sorting. If at least half equal their predecessor, add a tail cursor per bucket for at most 256 KiB extra. Place earliest records on the left and latest on the right, preserving order on ties. Unconditional two-ended writes on monotone development inputs gave just 0.917×, so fallback remains.
3. For `x = a*x+b; yield x >> k;` the entire transition is known. Arithmetic uses uint32 modulo 2³². Constants a, b and k are effect-free invariants and k lies between 0 and 31. For f(x)=a·x+b, f⁴(x)=a⁴·x+b·(1+a)·(1+a²). Keep x, f(x), f²(x) and f³(x), applying f⁴ to the oldest state and rotating outputs in order. Independent multiplies overlap. The final state remains fⁿ(x). Every record is generated without selecting by coefficients, lengths, seeds or tasks.

## Frozen comparisons

The [general producer](proven3.csv) compared 0.2, hoisted checks, unconditional fusion, split histograms, two-ended writes and the adaptive policy. Holdouts changed lengths, widths and distributions and included misleading hot/cold and cold/hot prefixes. Results take the median over three processes of geometric mean old/new ratios within each case.

| Held-out input | Cases per round | Adaptive vs 0.2 |
|---|---:|---:|
| Dense uniform | 150 | 1.236× |
| Excessive range | 100 | 0.944× |
| Ascending, descending, constant | 30 | 1.066× |
| Grouped repeats | 10 | 1.615× |
| Variable-length runs | 14 | 1.659× |
| Concentrated then uniform | 14 | 1.213× |
| Uniform then concentrated | 14 | 1.168× |
| All | 526 | 1.156× |

The [affine producer](proven3-affine.csv) used an independent program with four equivalent recurrences and a 0.2 baseline. Rotate start positions and pair forward and reverse order. Values are median μs across three rounds per group. Ratios follow the previous pairing. The first four rows use unseen coefficients, lengths and a different consumer.

| Length and distribution | 0.2 | One stream | Two | Four | Eight | 0.2 / four |
|---|---:|---:|---:|---:|---:|---:|
| 737 | 1.99 | 1.96 | 1.61 | 1.49 | 1.66 | 1.323× |
| 16381 | 44.00 | 43.75 | 35.50 | 32.00 | 35.62 | 1.375× |
| 63031 | 213.00 | 213.00 | 181.00 | 169.25 | 179.50 | 1.247× |
| 120217 | 358.00 | 356.00 | 297.00 | 269.25 | 295.00 | 1.318× |
| Public, stable ties | 219.50 | 216.50 | 165.50 | 143.50 | 165.00 | 1.537× |
| Public, reversed ties | 219.50 | 217.50 | 167.00 | 144.50 | 166.50 | 1.522× |

Check all keys, indices, answers and final recurrence state. The 24 public normal-order answers matched the 0.2 record (local archive, `upgrade/final.json`). One-stream gains varied between the two probes and were negligible for affine. Both cover overlapping work and their speedups cannot be multiplied. An [independent reduction test](proven3-fold.csv) suggested a further 1.081× in one round on public inputs after four-stream generation. Only the [prototype](../tools/proven3_fold.c) tested that rewrite. Every step needs separate alias and effect checks.

## Compiler integration

The [frontend](../compiler/affine.h) tracks a base variable and an affine expression modulo 2³². At most one product operand may depend on the variable. Distinct variables and calls invalidate the proof, including calls multiplied by zero. Equivalent proven forms share a generator. Comparing GCC [original](v3/rank-before.s) and [rewritten output](v3/rank-after.s) motivated explicitly advancing four elements with separate tail handling.

The reduction prototype became the general [fold statement](../runtime/rc_fold.h). Terms retain source order. Only the invisible accumulator splits across four streams. Partial tails and nonzero initial values are preserved. Define `GOODBOY_DISABLE_FOLD` to disable it independently. The [five application ablations](v3/ablation.log) share identical frontend output and static link options.

## Reproduction

```sh
d=$(mktemp -d)
cc -std=c11 -O3 -Wall -Wextra -Werror -Iruntime tests/proven_rank.c runtime/order.c -o "$d/test"
"$d/test"
python3 -B tools/proven3.py "$d/ordinary.csv"
python3 -B tools/proven3.py --affine "$d/affine.csv"
cc -std=c11 -O3 -Wall -Wextra -Werror tools/proven3_fold.c runtime/order.c -o "$d/fold"
"$d/fold" > "$d/fold.csv"
rm "$d/test" "$d/fold" "$d/ordinary.csv" "$d/affine.csv" "$d/fold.csv"
rmdir "$d"
```

[Independent regressions](../tests/proven_rank.c) include n=0, extreme coefficients, both tie orders, complete permutations and evaluation counts. Five builds passed 784 cases each, covering default, range checking, no four-stream, no new paths and no new paths with checking. ASan and UBSan also ran together. Define `-DGOODBOY_DISABLE_AFFINE` to disable only the state transform or `-DGOODBOY_DISABLE_PROVEN_RANK` to restore RcRank. For archived data use `--read` and the appropriate CSV path.
