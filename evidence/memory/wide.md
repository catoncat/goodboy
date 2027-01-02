# Integer limits of two handwritten baselines

The [scheduling](../../tools/remember/holdouts/optimum.py) and [inspection](../../tools/remember/holdouts/transfer.py) baselines accumulated scores in u32. Wrapping before optimization can reverse candidate ordering. The specification requires the mathematical optimum before extracting its low 32 bits. Both cases are within the [line length limit](../../stdlib/plain.c).

| Input | Length | Optimum | Low 32 bits | Original | Widened |
| --- | ---: | ---: | ---: | ---: | ---: |
| Scheduling, repeated `1` | 2,147,483,647 | 4,294,967,296 | 0 | 4,294,967,292 | 0 |
| Inspection, 715,827,883 copies of `05` | 1,431,655,766 | 4,294,967,294 | 4,294,967,294 | 1 | 4,294,967,294 |

Closed forms, reference-machine cycles and final-step executions agree without allocating billion-character strings. The longest measured line in both [scheduling](revision-optimum.json) and [inspection](revision-transfer.json) was 89,131 symbols, well below the overflow threshold even at the largest per-symbol cost. Historical short runs remain valid.

## Scheduling loses a maximum

Let M = 2³². Each 1 pays four and occupies two slots. Jobs may extend past input end. Alternating positions starting at the first attain F(n) = 4 × ceil(n/2). For n = M/2 − 1, the suffix optima at n−1 and n−2 are both M−4. All additions fit until the last backward step. Skipping yields M−4. Taking the job yields M, wrapped to zero by the original code. Widening correctly selects M then emits zero.

## Inspection selects a spurious minimum

Request 0 permits stations 0 or 1 and request 5 stations 2 or 3. A(m) gives minimum costs at 0 and 1 after m pairs 05 and one more 0. B(m) gives costs at 2 and 3 after the next 5. Starting at station 0 gives A(0) = (0,2). The [route table](../../tools/remember/holdouts/transfer.py) gives

```text
A(m)   = (6m, 6m+2)
B(m)   = (min(6m+5, 6m+2+3), min(6m+2, 6m+2+3))
       = (6m+5, 6m+2)
A(m+1) = (min(6m+5+4, 6m+2+4), min(6m+5+3, 6m+2+6))
       = (6m+6, 6m+8)
```

Take m = (M−4)/6 = 715,827,882. The largest intermediate through A(m) is 6m+3 = M−1. From A(m) = (M−4,M−2), station 2 has two candidates of M+1 while station 3 has M−2 and M+1. Wrapping M+1 to one makes both stations report one. The true minimum M−2 fits u32. Checking only the final range misses this error.

## Widening and proof scope

The [adapter](../../tools/remember/wide.py) accepts `widen(name, source)` for optimum and transfer only. Score storage, additions and comparisons use [signed 64-bit integers](../../LANGUAGE.md). Conversion to u32 occurs immediately before output. Indices, branching, recurrence direction and I/O stay fixed. Scheduling's eight slots grow from 32 to 64 bytes. The low three bits still select the slot because 2³² is divisible by eight, so wrapping `t+a+1u` does not affect indexing. Inspection keeps two endpoint costs and two row offsets.

For every representable n ≤ M−1, scheduling candidates are bounded by 7n and inspection candidates by 6n, both below 2³⁵. Widening suffices for integer range. The separate reachable-pair certificate covers candidate/reference increment equivalence modulo 2³². It excludes handwritten baselines, compiler and available memory.

## Small reproduction

Run from the root, omitting the first command with an existing build.

```sh
make -s -j1 kit
nice -n 15 python3 -B tools/remember/wide.py
```

The script checks baseline bytes against frozen records, then compiles original and widened code. Exhaustive inputs through length four and 18 more per task from three distributions cover 1,573 lines up to 1,001 symbols. Definitions, references and both baselines agree.

For extreme lengths, the script records reference states at block boundaries. Repeated states allow exact cycle skipping. It initializes temporary copies just before the critical step, restoring eight scheduling slots and the optimum or two inspection row offsets and costs. Feeding only the last symbol exercises the original addition, comparison and output paths and reproduces both failures and corrections. The check performs no timing and leaves frozen data intact. Historical measurements use the original baselines.
