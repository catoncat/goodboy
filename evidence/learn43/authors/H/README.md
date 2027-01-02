# Independent task bank H

The evaluator keeps the generator, categories, seeds, source expressions and validation materials separate from search. The course and search engine were unavailable during generation. The evaluator checks course overlap.

## Interface

Import `from bank import problems` here. `problems(split, seed)` returns a new ordered list of (category, prefix program) string pairs. Both arguments must be built-in integers. Use split 1 or 2 and seed 0 to 4294967295 inclusive. Invalid input raises ValueError. The generator uses only the Python 3 standard library, reads no external data and leaves global random state intact. Record the interpreter version, file digest, split and seed.

Each split has 140 problems, 10 in each of 14 categories. Ten rounds each contain one item per category, shuffled within the round. A preselected moderate first task is independent of the seed. Per split, 30 programs have 3–4 operations and 110 have 5–9. Categories identify construction methods. Tree counts need not equal minimal equivalent sizes or predict search time.

## Construction and guarantees

The splits use different constructors and independent pseudorandom streams. Structures sample variable transformations, piecewise selection, polynomial combinations and absolute-value folds. Each position allows 1024 candidate attempts. On exhaustion the entire split falls back to its validated seed 0. Development checks never triggered this. Different seeds may share tasks within a split.

- Bound every node's magnitude over the integer square. Variables are bounded by 28, addition and subtraction by summed bounds, products by multiplied bounds, extrema by the larger bound and absolute values by their input bound. Each must remain strictly below one billion.
- Evaluate 49 points of [−3,3]² in fixed order. Exact tuples deduplicate within a split. The low bit of CRC32 of signed 32-bit little-endian encodings assigns a unique split. Identical functions necessarily share a tuple and cannot cross splits even across seeds. Different functions agreeing on the small grid may merge conservatively. CRC32 partitions only.
- Reject inactive branches, constant operations and results matching a proper subtree or any program of at most two steps on the grid. Each axis must change on at least 15 adjacent edges, with at least 7 outputs and at most 15 cells per value. Each comparison side must win strictly on at least 7 cells. Absolute-value inputs must include enough of both signs.

## Validation

```sh
nice -n 15 shasum -a 256 -c freeze.sha256
nice -n 15 python3 -B verify.py
```

See `validation.txt`. The independent recursive parser evaluates both splits for 4 seeds over 57×57 inputs, checking all nodes, complete parsing, reproducibility, semantic uniqueness, quotas and activity. Another 64 seeds per split test size, order variation and first-task stability.

`max_abs_node` is the maximum magnitude over the domain. `min_outputs` and `max_mass` are minimum diversity and highest value frequency on the small grid. `panel_unique` counts uniquely identifiable tasks within a split over 32 independent draws of 12 distinct small-grid points. This measures finite-bank separation only. Validation emits no tasks, observations or solutions.
