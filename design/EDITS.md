# Maintaining a result as a sequence changes

Write one pure batch function, `fn f(xs: [u32]) -> u32`, that computes the result from scratch. Inside an ordinary function, declare `watch score = f with edits;`. The initial value is `f([])`. At every read, `score` must equal a fresh evaluation of `f` on the current sequence.

| Operation | Effect |
|---|---|
| `append score, x;` | Add `x` to the end. |
| `replace score, i, x;` | Set the element at zero-based index `i` to `x`. |
| `undo score;` | Remove the current last element. Do nothing if the sequence is empty. Earlier replacements stand. |

Indices and inputs are `u32`. Arithmetic wraps on overflow. An out-of-range index is a runtime error. Updates take effect immediately, even when no read follows. For programs that never replace a past element, the existing append-only and `with undo` forms remain available.

Compile and run with `build/goodboy run program.boy`. To inspect the method the compiler selected, use `build/goodboy check --explain program.boy`. For a baseline that recomputes the same source from scratch at each step, use `build/goodboy run --history=batch program.boy`. The `--history=tree` option disables two advanced optimizations for editable aggregates only. Build a standalone executable with `build/goodboy release app program.boy`.

## Supported computations

This first version handles the following cases. Efficient updates are not guaranteed for every program.

- **Pure aggregates and equivalent simple loops.** These include ordered combinations built around `sum`, where `before` binds a strict prefix. Expressions can use addition, subtraction, multiplication and bitwise operations on individual events. Multiple independent prefix sums may be multiplied together. Single-level `product`, `maximum` and `parity` are also supported. If an aggregate is known to be pure but has no compact representation, the compiler falls back to recomputing the original function.
- **Recurrences.** Initialize one or more `var` bindings to `u32` constants, then make one pass with `each i in len(xs)`. The loop may use `let` and assign to the variables in source order. Each update must be affine in the previous state and the position. Multipliers can depend solely on `xs[i]`. Expressions support addition, subtraction, multiplication, bitwise operations, division and remainder by a nonzero constant. Up to ten registers are available. Reading the position itself uses one. The final result may be a `u32` expression combining these quantities.
- **Counters with resets.** A counter starts at zero. A condition on a single event determines whether to increment, hold or reset it. An optional peak value also starts at zero. After each increment, compare and update the peak with `if`, then return the peak at the end. When tracking a peak, increments must be 0 or 1. A function returning just the final counter may use more general event weights.

The compiler rejects ordinary functions for which it cannot establish the required semantics. Check the result independently against the original batch program. See the [language reference](../LANGUAGE.md) for the basic syntax.

## What changes when one element is replaced?

In the [parcel example](../tests/edits43/measure.boy), each pair of an earlier weight `a` and a later weight `b` adds `a × (b + 1)` to the bill. Changing position `i` from `x` to `y` changes the bill by

```text
(y - x) × (sum of all other weights + number of parcels after i)
```

The compiler splits each contribution into `a × b` and `a`. The first term is symmetric. The second depends on how many parcels follow `a`. In addition to the original records and current result, the program needs only the sum of the weights. In general the compiler checks that each mixed term has the same coefficient after swapping positions, while preserving the positional effect of terms that use only one side. All arithmetic uses `u32` addition, subtraction and multiplication. No inverse or division by two is needed. Appending or removing the last element also changes contributions from earlier elements, which are accounted for separately. Replacement takes constant work regardless of history length.

When it cannot prove that symmetry, the compiler tries to derive a summary for each contiguous segment that can be merged in order. Products of independent prefix sums can select the same event multiple times. In the [energy example](../examples/edit_energy.boy), splitting the prefix directly into left and right parts takes four numbers. Disabling this optimization and expanding all relative orders and coincidences of positions takes seven. Both approaches return 29, 85 and 4.

Ordinary loops can also produce summaries. The [crate settlement example](../tests/edits43/independent/2/crates.boy) represents a segment as a linear transformation of the incoming state plus an offset. The compiler first checks that each assignment preserves this form, then evaluates the zero vector and unit vectors to obtain the coefficients. Merging applies the right segment after the left. Sampling only zero and one would mistakenly accept squaring. The compiler must reject [this counterexample](../tests/edits43/edit_affine_nonlinear.boy).

The [archive scan](../tests/edits43/independent/3/transcription.boy) needs to know whether a segment contains a break, how many consecutive pages it can extend at either end, and the longest run inside it. A merge also considers the left suffix joined to the right prefix. Keeping only the two maxima would miss runs across the boundary.

Segment updates store the original elements and a summary for each segment. Capacity grows with the largest history seen so far and can be reused after removing elements. A replacement recomputes only the path to the root. For a fixed program this takes O(log n) merges, and reading the root takes O(1). Growing the array during an append may move the entire array. The constant-time difference method also retains all original values. None of these structures recover facts that were never recorded.
