# Two-roll ribbon cutter

A curtain workshop must cut five strips in ticket order. The cutter reads the next length but displays only the index. Lengths 2, 2, 3, 3 and 5, including kerf, admit 30 orders. Splitting, reordering, splicing, replenishing or undoing cuts is forbidden. The left roll starts connected.

| ID | Command | Cost and effect |
|---:|---|---|
| 0 | `ask ticket` | One tick for the next length |
| 1 | `ask pair-total` | Two ticks for the next two lengths combined. Disabled with one left |
| 2 | `ask gauge` | One tick for remaining stock on the connected roll |
| 3 | `do left` | Cut left in one tick plus any switching cost |
| 4 | `do right` | Same on the right |

Decimal readings leave state unchanged. A silent cut requires sufficient stock and leaves its roll connected. Shortage alarms cannot be probes. Guarantee the deadline for all orders, minimize worst-case readings, then prefer lower IDs.

With stock 7 and 8, switching cost 1 and deadline 12, read the pair total. For 7 cut both left and the rest right. For 8 reverse the roles. For 5 cut both left and reason further. A mistaken roll choice is irreversible.

## Sampling and verification

`cases.tsv` lists left stock, right stock, deadline and switching cost. Baseline search found the earliest guaranteed deadline for nine settings. Include one tick below, exactly at and one above each. Sampling favors boundaries without consulting learned performance.

| Left | Right | Switch | Earliest | Worst reads there |
|---:|---:|---:|---:|---:|
| 7 | 8 | 0 | 9 | 3 |
| 7 | 8 | 1 | 12 | 3 |
| 6 | 9 | 1 | 14 | 4 |
| 9 | 9 | 0 | 7 | 2 |
| 9 | 9 | 1 | 8 | 2 |
| 10 | 10 | 1 | 7 | 1 |
| 8 | 11 | 2 | 7 | 0 |
| 8 | 8 | 2 | 10 | 2 |
| 5 | 10 | 2 | 14 | 2 |

From the root set `d` to this directory and run `python3 -B "$d/judge.py" build/goodboy`. Append the memory path to also check two standalone plans and one rejection without output.

```sh
python3 -B tests/practice43/final/final4/judge.py build/goodboy evidence/practice43/final/course.mem
```

The independent judge retains original order IDs and roll choices, reconstructing stock from history. It minimizes worst-case time for each increasing reading limit, then picks the first legal action preserving optimality at each step. The baseline passed all 27 cases, with 9 infeasible and 540 timely starts across 18 feasible settings. For 98 query prefixes test interruption and invalid replies separately. Coverage assumes known order size, accurate operation and no insertions.
