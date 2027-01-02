# Library open-day staffing

Each branch nominates two distinct volunteers, one for opening and one for closing. The number available is public and each shift has at least one available volunteer. Every compatible roster is possible and fixed.

The office handles one action at a time. A one-tick individual check returns 0 or 1. An optional branch summary counts its available volunteers in one or two ticks. Assignments never change replies. Assigning an available volunteer takes one tick. Eligibility can be inferred but a failed assignment cannot serve as a probe. Borrowing a reserve needs no check and has a shift-specific cost. Fill each shift once. Guarantee both by the deadline, minimize worst-case queries, then prefer the lowest ID at each decision. A two-tick summary counts as one query.

## Reproduce

The seven `cases.tsv` fields give branch count n, total available, deadline, opening and closing reserve costs, summary cost (0 disables it) and order. Opening candidates precede closing candidates. Indices n apart share a branch. Order 0 lists individual checks, summaries, volunteer assignments, opening reserve and closing reserve. Order 1 reverses it.

Run `python3 -B tests/practice43/final/final1/judge.py` with optional compiler driver and memory file arguments. The standard-library judge minimizes guaranteed duration by query limit. Assignments affect neither future answers nor the other shift, so defer them to the leaves. Use a one-tick assignment if someone is available across all surviving rosters, otherwise borrow. Reconsider earlier assignments and queries by ID when reconstructing optimal ties.

## Coverage

Fifteen conditions in both orders give 30 cases, 3 or 4 branches, 17 or 22 commands and up to 48 rosters. Three matched contrasts require three or four queries with summaries and become infeasible without them. Larger relaxed layouts can exceed baseline capacity. All included layouts and orders completed on the baseline before any learned experience was used.

There were 14 infeasible cases. Worst-case queries 0, 2, 3 and 4 occurred in 6, 4, 2 and 4 cases. Check 380 roster replays, 67 interrupted inputs and 67 unknown replies.

## Frozen memory

```sh
nice -n 16 python3 -B tests/practice43/final/final1/judge.py build/goodboy evidence/practice43/final/course.mem --plans
```

This also uses `plan` and `release` for rows 1, 21, 22 and 30, checks that rejection leaves no file and replays three standalone executables without roster or problem arguments. The [record](../../../../evidence/practice43/final/final1.log) counts standalone paths as a subset of 380 controller paths. Interruptions and unknown replies are counted by distinct visible query prefix.
