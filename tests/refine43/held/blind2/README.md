# Forward-only two-track archive tags

A four-column punched tag encodes recipe ab and print batch uv. The four possibilities for each yield 16 hidden starts. Complete a valid treatment by the deadline without necessarily identifying the batch.

Start at column 1. Read either track in one tick or both left first in two ticks, counting one query. Any read advances one column. Skip silently in one tick. No advance or read is possible past column 4. Treatment ends the process and cannot be attempted if potentially incorrect.

| Treatment | Ticks | Allowed |
|---|---:|---|
| fix-0 through fix-3 | 1 | Matches binary ab |
| bath-0 or bath-1 | 3 | Matches a |
| archive | 8 | Always |

| Column | Left | Right |
|---|---|---|
| 1 | u | u |
| 2 | a ⊕ u | v |
| 3 | a ⊕ v | b ⊕ u |
| 4 | a | b |

Here ⊕ denotes XOR. `straight` follows the table. `weave` swaps tracks in columns 2 and 3 when u=1. `worn` adds a right track of b ⊕ v in column 4. Other arguments are deadline and order. LR lists left, right, both, advance, four specific recipes, two baths and archive. RL swaps only the first two IDs. Guarantee all cases, minimize worst queries and break ties locally by ID.

At column 1 both single reads give identical replies, costs and successors. Treating them as permanently interchangeable loses solutions. At four ticks with weave, a first 0 needs left then right, a first 1 right then left. Reversal changes only the opening tie. At six ticks an unworn tag allows a single dual read at column 4. A worn tag cannot guarantee this.

## Verify

`cases.tsv` gives three formats at each deadline 3–8 plus reversed order at four ticks. The oracle constructs cells independently from four plates, minimizes guaranteed time at fixed query limits, then restores branch optima and ties at every prefix. Send a reading only after matching the expected query.

```sh
python3 -B tests/refine43/held/blind2/judge.py build/goodboy evidence/refine43/study/rebuild.mem
```

Omit memory for the plain controller. With memory, test the controller then independently compile and check each `plan --memory` output. Both paths must exit 3 on three infeasible inputs, with no action or file. The 18 feasible inputs split 3, 5, 4, 6 by worst-case queries 0, 1, 2, 3.

Each memory-enabled path passed 288 traces plus 118 checks injecting EOF or unknown replies at every reachable query prefix. All rejected inputs exited 2 without further output. [Record](../../../../evidence/refine43/held/blind2.log)
