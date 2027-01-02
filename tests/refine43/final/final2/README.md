# Restoring a slide tray

Slides 1 through N are initially sorted or one has moved at most K positions while all others retain relative order. Restore ascending order within D ticks from every possible start. Headerless `cases.tsv` gives N, K and D, with N from 3–5, K from 1 to N−1 and D from 0–64. Every operation costs one tick.

| ID | Command | Effect |
|---|---|---|
| 0 through N−2 | `do align-i` | Silently sort slots i and i+1 for one-based i. Already sorted pairs are legal. |
| N−1 | `ask crease` | Return the left slot of the adjacent inversion, e.g. `s2`, or `clear`. |
| N | `ask slant` | Direction needed by the most displaced slide, `early` or `late`. Return `pair` for an adjacent transposition or `clear` if sorted. |

A single insertion leaves at most one adjacent inversion. Every effective swap moves the displaced slide one step closer while preserving this property. Both 1,4,2,3 and 1,3,2,4 return `s2`, but the first still needs work after one alignment. Minimize worst-case queries then prefer lower original IDs at every step. Spare ticks can favor ineffective moves.

## Verify from the root

```sh
nice -n 16 python3 -B tests/refine43/final/final2/judge.py build/goodboy
nice -n 16 python3 -B tests/refine43/final/final2/judge.py tools/refine43/goodboy evidence/refine43/renew/new.mem
```

The standard-library judge enumerates and deduplicates starts by actual removal and insertion. It solves on permutation tuples by comparing worst-case queries across all replies. Compute direction from slide displacements. Retain IDs and the full reply tree. If actions go unused, solve again with only used actions and original IDs and compare complete trees.

Compile the controller once and replay all feasible starts, checking commands, time, worst-case queries and status. Every reachable query prefix tests EOF, unknown and currently impossible replies of the same type, requiring immediate exit 2. Infeasibility requires exit 3 and no commands. Only the oracle removes actions.
