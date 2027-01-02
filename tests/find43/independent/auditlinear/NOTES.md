# Prefix storage for two frozen examples

The two examples fit the state budget. `clearing` requires 52 auxiliary `u32` values and `event_charges` requires 2, for a total of 54 with 9 of the 63 slots free. This count covers mutable intermediate state retained across operations. The empty prefix is the literal constant 1. The total and undo log are excluded by the problem definition. Read-only transition coefficients can be embedded in the updates. An undo only needs to pop the final event residue. The analysis proves feasibility without modifying source or invoking the compiler. It does not establish that the compiler can derive this construction automatically.

## Measurements by depth

For the cost f of one k-tuple, at depth d the row index is the first d symbols and the column index is the remaining suffix. The equal-row baseline omits all-zero rows. The last column reports the exponent of 2 in each pivot and its multiplicity during elimination modulo 2³².

| Example | d | Matrix | Distinct nonzero rows | Linear state | Pivot exponent × count |
|---|---:|---:|---:|---:|---|
| clearing | 1 | 8 × 512 | 8 | 8 | 1 × 8 |
| clearing | 2 | 64 × 64 | 48 | 36 | 1 × 24, 3 × 12 |
| clearing | 3 | 512 × 8 | 32 | 8 | 1 × 8 |
| event_charges | 1 | 4 × 16 | 2 | 1 | 0 × 1 |
| event_charges | 2 | 16 × 4 | 2 | 1 | 0 × 1 |

Grouping equal rows gives 88 + 4 = 92 counters. The linear representation saves 38, including 24 from the third level of `clearing`.

## Explicit updates

In `clearing`, decode the low three event bits into a market and track (w,v). There are four markets and two tracks. Brackets denote an indicator, 1 when the condition holds and 0 otherwise. Initialize all layers to zero. On append, apply the following updates in order with `u32` wrapping.

1. Add D[w,v] to the total. D[h,t] holds the sum of costs of all eligible triples if the fourth event were (h,t). This uses eight slots.
2. Use the event as the third item. For every h ≠ w and t ∈ {0,1}, read N, E and B for market pair (h,w). Set L to B when v = 0 and to N − B when v = 1. Add `27500 N + 6250 E + 12500 L + 3750 [v ≠ t] N` to D[h,t].
3. Use the event as the second item. For each h ≠ w let U = A[h,0] + A[h,1]. Add U, A[h,1−v] and v U respectively to N, E and B for (h,w). These track the number of ordered pairs, the number changing tracks on entry and the number whose second track is 1. This uses 4 × 3 × 3 = 36 slots.
4. Use the event as the first item. Increment A[w,v]. This uses eight slots.

L therefore counts pairs that change tracks between items two and three. For any fixed fourth item, the four accumulated charges agree term by term with the source function. Same-market pairs cost zero and require no storage.

In `event_charges`, let x be the low two bits. Add [x = 3] Q to the total, then [x = 2] P to Q, then 7 [x = 0] + 11 [x = 1] to P. P sums opening charges and Q sums confirmed opening charges. Reset the state for each input line.

Both examples undo in reverse order, replacing each addition with subtraction. The operands of each update have then returned to their pre-append values. An empty log makes undo a no-op. No per-layer snapshots are required.

## Independent construction and verification from the cost table

The script constructs a second set of coefficients directly from the complete cost table. Let R = Z/(2³²) and let B₀ contain just the row f. At each level split each row of B into equal pieces indexed by the next symbol x and stack them as F. Factor F = C B′ and collect the corresponding rows of C by x into T_d(x). For the last level, use the single column F as C and set B′ = [1]. The layers satisfy

    B_(d−1)[:, x·suffix] = T_d(x) B_d[:, suffix]

At each step select a nonzero pivot p = 2^t u with the smallest exponent of 2 in the residual matrix and retain its row b. Every entry z of the pivot column is divisible by 2^t. Record q = (z / 2^t) u⁻¹ mod 2^(32−t) and subtract q b from the corresponding row. Only odd u is inverted. Exact division uses the chosen integer representatives. Each step clears a whole column. Once the residual vanishes, the recorded coefficients form C. The script checks the product entry by entry. In particular, all `clearing` costs are even, so ranking the matrix over the field modulo 2 alone would lose nonzero responses.

For each prefix p, the script checks that the product of its transitions times the current B reproduces the entire original row for p. This covers all suffixes at each layer. The final scalar for any tuple therefore equals f. For an arbitrary history let S_d sum the path row vectors for all subsequences of d strictly increasing positions. On appending x, update from k down to 1.

    S_d += S_(d−1) T_d(x)       S_0 = 1

Each new subsequence ends in x. Descending updates use an event only once. By induction, S_k equals the total of the nested source loops at any history length, including with wraparound. Ascending subtraction inverts the update. This construction establishes an upper bound without assuming a general lower bound on machine state.

## Reproduction

Run `python3 -B check.py` from this directory using Python 3.8 or later and its standard library, then `shasum -a 256 -c freeze.sha256`. The script checks fixed SHA-256 digests for both `.boy` files and manually represents the two pure functions and residue ranges. It does not parse the language or simulate text I/O.

- The generic factorization and the independent explicit updates each passed exhaustive checks of 4096 and 64 tuples respectively.
- Each example passed 1152 fixed-seed checks of the total after an append or undo against direct enumeration of position combinations. The cases include arbitrary high bits of `u32` inputs and undo on an empty log.
- For `clearing`, 30 zeros, 30 twos and 30 zeros yield 27500 × 30² × C(30,2) = 10766250000, wrapping to 2176315408. For `event_charges`, 900 each of 0, 2 and 3 in sequence cost 7 × 900³ = 5103000000, wrapping to 808032704. Undoing every event restored every slot to zero in both examples.
