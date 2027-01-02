# Loading four packages

Four sealed packages must be sorted by nondecreasing weight. The manifest gives counts per weight class. Any adjacent pair can be weighed (left heavier, right heavier or equal), silently swapped in one tick or silently sorted heavier-right at fixed cost even when already ordered. Actions are always legal and serial. Guarantee the deadline for all possible orders, minimize worst weighings, then choose the earliest ID at each decision.

## Inputs and controls

Rows contain starts, deadline, weighing cost, sorting cost and button order. Each four-digit group is a start. Include every distinct permutation per manifest. IDs 0–2 compare left, middle and right pairs, 3–5 swap and 6–8 sort. Neighboring rows reverse order only.

With four distinct weights, one-tick weighing and three-tick sorting, minimum deadlines for allowances 0–5 are 16, 15, 14, 12, 11 and 10. A silent 16-tick plan sorts both outside pairs, swaps the middle, then sorts both outside pairs and the middle. Reducing sorting to two ticks cuts the ten-tick worst weighing count from five to three. The other manifests repeat the lightest or middle weight, changing the checks needed in eight ticks.

## Oracle

Run `nice -n 16 python3 -B tests/refine43/sealed/sealed1/judge.py build/goodboy` from the root, optionally appending memory. The Python standard-library checker enumerates permutation sets without deadlines or IDs. Increase weighing allowance by layers, using the previous layer's worst reply duration and reverse shortest paths through swaps and sorts until no improvement. Recover local ties in input order and verify queries, branches, action order and termination.

Eleven pairs gave 22 cases with four infeasible. Worst counts 0–5 occurred in 2, 2, 4, 6, 2 and 2 cases. Check 384 feasible starts, 88 interruptions and 88 unknown replies. These variants share one mechanism and were selected independently of learning results.

## Frozen replay

```sh
nice -n 16 python3 -B tests/refine43/sealed/sealed1/judge.py tools/refine43/goodboy evidence/refine43/probe/paired.mem --plans
```

Omit `--plans` for controller only. The [record](../../../../evidence/refine43/sealed/sealed1.log) covers both paths. Generate, compile and run each feasible standalone plan using weighing replies alone. The same 384 paths count once. EOF and invalid tests cover all visible query prefixes. This checks guarantees, worst weighing counts and ties without inferring search savings from runtime.
