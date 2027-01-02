# Learning state from future charges

The [development set](protocol.md) separates correctness, preservation of exactly the distinctions needed by future operations, and speed. Dimensions exclude total, any observed length and the undo stack. These research programs used Goodboy 0.4.2.

## Bidirectional certificates

For ordered-pair matrix M and history count row h, z = hM lists all possible next charges. Two append-only histories agree for all futures exactly when their current observables and z agree. The empty suffix exposes current values and one event can distinguish any response column. Appending x charges z[x] and updates z by M[x,:], preserving equality.

The [integer eliminator](../../tools/remember/coordinates.py) swaps and negates columns and adds integer multiples of other columns. It independently verifies both identities for update A, readout R and projection P.

```text
A = M Pᵀ       s = hA = z Pᵀ
M = A Rᵀ       z = s Rᵀ
```

The first recovers internal state s from responses, the second recovers all responses. Append charges s·R[x] before adding A[x]. The identities hold modulo 2³² without runtime division. This does not prove minimum bit storage. Undo removes A[x] before refunding from restored state, requiring a stack proportional to active history.

## Parcels

The [charge](../../tests/parcels.future) is a·(b+1) for weights 1–4. Total weight m gives responses (2m,3m,4m,5m), so 3m−2m recovers m. A histogram uses four cells and the [old column selector](../../tools/intent42/future.py) three. Natural elimination, row-GCD grouping and five-order search emitted byte-identical [one-cell code](learned-parcels.boy).

Histories [1,3,2] and [2,1,3] both cost 16 and weigh 6. Appending cannot distinguish them. Undo then append 1 gives 12 and 10, the shortest distinguishing sequence. [Differential checks](parcels.log) cover 5,461 histories through length six, 4,005,540 short suffix comparisons under both contracts and 22,000 appends testing wraparound. The identities establish the unbounded result.

[Whole-process timing](coordinates.log) on macOS ARM64 includes I/O. Each distribution used a warm-up and eight shuffled and reversed runs. Entries give paired median baseline/five-order CPU ratios and the geometric mean across distributions.

| Contract and baseline | Uniform | Biased | Runs | Mean |
| --- | ---: | ---: | ---: | ---: |
| Append, histogram | 1.0272 | 1.0234 | 1.0330 | 1.0279 |
| Append, column selection | 1.0342 | 1.0218 | 1.0977 | 1.0507 |
| Append, identical natural source | 1.0110 | 1.0472 | 1.0048 | 1.0208 |
| [Undo](learned-undo.boy), histogram | 1.0034 | 1.0019 | 1.0642 | 1.0228 |
| Undo, column selection | 1.0130 | 1.0191 | 1.0263 | 1.0195 |
| Undo, identical natural source | 1.0021 | 1.0149 | 1.0138 | 1.0102 |

Append derivation took 36, 12 and 85 µs CPU for natural, grouping and five orders. Five-order compilation took 112,123 µs. Median uniform runtime was 5,451 µs versus 5,513.5 µs histogram. [Raw runs](coordinates.json) show about 2% differences for identical source, precluding a stable claim about multiple orders.

## Invoices

Counts and level sums for four regions give eight cells. Level sums for revisions 0–2 and counts for 1–3 give three each. An [independent construction](stability.md) checked 45,056 coefficients across the original and ten ±1 perturbations of five rates. The same nonzero order-14 minor proves rational rank 14 given the construction. Earlier random and guided searches with 144 fixed-seed proposals each returned 14 terms on just two of ten variants.

The [comparison](coordinate-eval.log) obtained 14 on all 11 matrices with natural elimination, five orders and old natural column selection. Median CPU times were 9.726, 67.579 and 32.034 ms. Combined update/readout nonzeros were 12,018, 11,706 and 12,100. Five orders reduced sparsity cost on only five tables. On the original, column selection used 1,100 versus 1,128 nonzeros. Grouping took 0.243 ms but needed 64 cells.

## Printing and excess distinctions

Divide each nonzero row by its GCD g, merge identical normalized rows and add g to one group per update. Four machines and three levels yield 12 groups. [Direct, random, guided and archived solutions](stability.md) have identical sorted coefficients. Across 60 events, grouping and old selection use 240 nonzeros each versus 260 for both elimination methods. With 64 internal codes the totals are 256 and 272. [Earlier application timing](../v42/intent-blind.log) gave median CPU of 8,383.5 µs for histograms and 6,717 µs for the archived solution, paired ratio 1.2302×. This supports sparse storage without isolating a guided search benefit or timing the new elimination code.

**Wraparound counterexample.** Repeat code 4 or 32 exactly N = 2³¹ times. These represent the same machine at three minutes, level one and five minutes, level two. Responses for three same-machine levels are (15,57,114) and (25,75,170), zero elsewhere. Differences are even, so multiplication by N makes them equal modulo 2³². Totals C(N,2)×15 and C(N,2)×75 both wrap to 1,073,741,824. Lengths match. No append can distinguish them. Grouping puts 3N and 5N in different cells, each wrapping to nonzero 2³¹. Even responses plus total and length cannot recover that grouping. The [symbolic check](coordinate-eval.json) allocates no huge input.

## Limits and reproduction

The [evaluator](../../tools/remember/coordinate_eval.py) checked both directions and wraparound on 113 matrices. Five orders minimize dimension, nonzeros and coefficient bit length in sequence. On 70 ordinary small tables, 29 used fewer cells than old natural selection and the rest tied. Of 30 signed or large-integer stress cases, 15 exhausted the 2,048-bit coefficient cap for every order and fell back to all responses. Ten regressed from one cell to two. Derivation timing uses one process per table. Five-order and old selection include built-in proofs. Natural elimination and grouping exclude independent verification. Nonzeros measure static coefficients only.

Use Python 3.11+ from the root. The first three commands read archives, the next two check constructions and code, and the last two overwrite timings and records.

```sh
python3 -B tools/remember/stability.py --read
python3 -B tools/remember/coordinate_eval.py --read
python3 -B tools/remember/coordinate_bench.py
nice -n 15 python3 -B tools/remember/stability.py
make kit && nice -n 15 python3 -B tools/remember/parcels.py
nice -n 15 python3 -B tools/remember/coordinate_eval.py --record > evidence/memory/coordinate-eval.log
nice -n 12 python3 -B tools/remember/coordinate_bench.py --record
```
