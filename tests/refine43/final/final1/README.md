# Relaying a schedule correction

Five mountain stations form a chain. The first has a revised time and the last must receive it before the deadline. Each link has a different channel 0–3. The actual permutation is unknown, possibly with partial information on the first link.

- A one-tick single-channel send forwards a copy downstream on a matching link from an informed station. An ineffective send still costs time. No acknowledgment is returned.
- Dual send activates 0 and 1 simultaneously using only copies available before the action. It cannot cross two links in one action. Cost includes setup.
- A query reveals one link's channel without forwarding or revealing delivery status.

Guarantee all permutations, then minimize worst-case queries and prefer earlier button IDs. With first link 0 or 2 and one-tick dual send, opening on 0 alone has the same effect as dual. With 0 or 1 dual guarantees progress. The two sets have equal size.

## Cases

Read deadline, dual cost, query cost, button order and first-link choices (`all`, `01` or `02`), preserving leading zeros. Buttons 0–3 send, 4–7 query links in order and 8 sends dual. Neighboring rows reverse IDs only. For one-tick queries the minimum deadlines are

| Dual cost | First | No queries | ≤1 | ≤2 |
|---|---|---:|---:|---:|
| 1 | all | 9 | 9 | 7 |
| 1 | 01 | 8 | 6 | 6 |
| 1 | 02 | 8 | 8 | 7 |
| 2 | 01 or 02 | 10 | 8 | 7 |

## Verification

Run `nice -n 16 python3 -B tests/refine43/final/final1/judge.py build/goodboy` from the root, optionally appending a memory path.

Enumerate channel permutations and solve the shortest weighted common supersequence of remaining strings. A dual send matches one 0 or 1 per string. Queries are invariant to sends, so branch first for minimum-time computation and retain original send order within each path. Recurse by query allowance. Restore interleaving for actual tie checks by trying IDs in order at each local optimum.

Eight pairs gave 16 baseline cases, four each needing zero, one or two queries and four infeasible. Check 168 complete feasible permutations, 18 interruptions and 18 unknown replies. Larger deadlines can exceed baseline capacity. Included cases were conclusive on the baseline and selected without learned performance.
