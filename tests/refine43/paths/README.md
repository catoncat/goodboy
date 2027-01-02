# Replaying the second evaluation one path at a time

Build Goodboy first, then run serially from the root.

```sh
nice -n 18 python3 -B tests/refine43/paths/check.py
```

Use archived `evidence/refine43/sealed/trials.tsv`, tasks and solver to recheck 64 original inputs and 39 distinct feasible endpoints. Include 18 infeasible originals. This rerun leaves training, method selection and evaluation metrics intact.

- `independent.py` solves each task and endpoint separately. It reuses physical actions from the first and third family judges and reimplements the second family's single-world transitions. Group by visible replies, keep private remaining times per state, and minimize worst-case queries at each branch with original-ID ties. Replay every start and match the maximum query count.
- `paths.boy` creates fresh contexts for reference 20 and 25 candidates using archived masks, deadlines and original arguments. Record search costs first, then recover original action IDs from `ap_trace` for all starts. Determinism makes identical action sequences from each true start sufficient to cover actual replies.
- `check.py` verifies infeasibility, questions, action sequences, endpoint agreement and five counters. Paths count candidate/start pairs even when branches overlap. The reference contributes only cold solves and cost totals.

No case exceeded limits. Archived retries and new overruns fail explicitly. The audit covers internal policies and raw search costs before probe charges. Selector costs are excluded. Family judges separately test generated I/O and invalid replies. See `validation.log`.
