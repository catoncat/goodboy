# Calibrating four exhibit displays

After a restore, any of 24 permutations may connect four feeds to four screens. Restore ABCD remotely without inspecting the screens directly or writing to specific ports. Rewiring can make a later reading more informative.

- `swap12`, `swap23` and `swap34` exchange adjacent feeds silently in one tick.
- `total` reports the number of correct screens in one tick.
- `lamps` reports Y or N for each position at the cost of argument one.
- `preview` reports the first two contents, such as CD, at the cost of argument two.

Each reading counts once. Guarantee success by deadline (argument three), minimize worst-case readings, then prefer lower IDs. Argument four, `local` or `mirror`, lists the six actions as above or in reverse. Names and costs stay fixed. `cases.tsv` pairs twelve conditions with their reversals.

## Independent oracle

Swaps are bijective and one reading can give at most twelve replies, so at least two observations are needed. Maintain candidate original wirings and the current permutation of original ports. Swaps affect only the latter and readings only the former. Across any number of silent steps there are 24 permutations and inversion count gives the minimum swaps between two.

For each candidate set compute the minimum guaranteed time for all 24 permutations at a given query limit. A singleton needs only the distance to the target. Otherwise enumerate reading location and type, adding travel and reading costs to the slowest reply branch. Skip uninformative reads. All useful ones strictly shrink the set, also allowing an independent unlimited check.

| Lamps, preview | ≤2 | ≤3 | ≤4 | Unlimited |
|---|---:|---:|---:|---:|
| 2, 8 | 15 | 11 | 11 | 11 |
| 4, 7 | 14 | 13 | 12 | 12 |
| 3, 5 | 12 | 12 | 11 | 11 |

At costs 4 and 7, twelve ticks require four readings in the worst case. Under ordinary order CDAB and DCBA return totals 0 and 1 before swapping feeds 3 and 4 produces lamp results NNNN and NYNY. Fourteen ticks allow a preview first and at most two observations.

Extra swaps are legal within the deadline. Recover actions from the minimum-time table by recomputing the lowest feasible query count at each step, then taking the first qualifying ID and continuing on actual replies. This also tests whether hidden facts affect identical visible histories.

## Reproduce

Run `python3 -B tests/practice43/final/final2/judge.py` with optional executable and memory file. The standard-library script compiles serially and removes each output. It checks `plan` and `controller`, independently compiles successful sources, replays all starts and tests EOF and impossible replies at each distinct query prefix. Failure requires exit 3 without a file or success message.

Of 24 baseline cases, 18 yielded executables and 6 had no guarantee. Each entry point passed 432 complete paths and 388 interruption or invalid-reply checks. Orders and budgets share one mechanism.

```sh
nice -n 16 python3 -B tests/practice43/final/final2/judge.py build/goodboy evidence/practice43/final/course.mem
```

Both paths with frozen memory passed the same checks including every tie. See [validation.log](../../../../evidence/practice43/final/final2.log).
