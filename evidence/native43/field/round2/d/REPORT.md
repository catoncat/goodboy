# D2: signed products through absolute quotient joins

The C11 solver unifies multiplication and absolute multiplication. Project only nonzero targets. Emit absolute operand values and exact absolute target quotients. Insert the operand before querying the quotient to allow squares. Check signs and zero rows on matching chains. This eliminates short-product enumeration and two-pass long-product search. For expensive residuals, subtract a leaf from the target or vice versa and reuse the matcher. The 192-entry chain cap, early stopping and sample merging can miss valid solutions.

Attempts count generation, additive probes, coverage pairs, four absolute-value filters, factor tests and chain comparisons. Counts differ between versions. Inputs must have coordinate magnitude ≤28 and target magnitude ≤2 billion.

| Set | D1 pass/wrong/abstain | D2 pass/wrong/abstain |
| --- | --- | --- |
| Original 64 | 63/1/0 | 62/2/0 |
| Fresh 350 | 283/57/10 | 287/55/8 |
| Hold 500 | 410/70/20 | 413/68/19 |

Synthetic trees use four to ten operations, 12 inputs and 116 checks. Hold changed multiplication and constant frequencies and was opened after selection. D2 gained three without losses there, but regressed on original task 39 due to absolute-value placement. On fresh, depth-eight p passed 268, depth-nine q passed 282, quotient index r passed 285 and early-stopping s passed 287. Variants t and u tested stopping and ranking.

| Cost | D1 | D2 |
| --- | ---: | ---: |
| Source bytes | 6064 | 5687 |
| gzip -n bytes | 2468 | 2354 |
| Executable bytes | 34048 | 34104 |
| Static data bytes | 8192000 | 6782976 |
| First hold peak RSS bytes | 8110080 | 7372800 |
| Fresh CPU s | 0.42 | 0.32 |
| Hold CPU s, reversed order | 0.60 / 0.55 | 0.55 / 0.56 |

Hold averaged 1.15 → 1.11 ms/task, near noise. Both link only libSystem. The original workspace includes `old.c`, the D1 copy, `solve.c`, a checker reusing the judge's evaluator, raw outputs, logs, scores, timings, inputs and generated trees.

In a fresh copy of the original `second/` workspace run the following commands.

```sh
shasum -a 256 -c SHA256
nice -n 15 cc -O2 check.c -o check
nice -n 15 sh run old
nice -n 15 sh run solve
nice -n 15 sh validate
```
