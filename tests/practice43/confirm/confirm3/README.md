# Collect equipment before closing

Exactly two of five exhibition stations hold late audio-guide returns. All ten combinations are possible. Boxes look alike and cannot be opened. Collect both full boxes, optionally others, visiting each station at most once. Guarantee the deadline, minimize worst-case queries, then prefer the lowest action ID.

Start at (0,0). A through E are at (1,0), (2,1), (0,2), (1,3) and (3,3). A pickup combines Manhattan travel at one tick per unit and fixed packing time even for empty boxes. `close` returns to base and ends the route. Missing equipment means failure. Queries cost one tick. Travel and packing reveal nothing.

- Before departure query `floor` and `series` once each. The former counts registered stations among A and B. The latter totals registered units, with one each at A, B or C, two at D and three at E.
- After departure, each stop allows one local `read`. The register counts registered stations here and next in A, B, C, D, E, A, regardless of previous pickups.
- With three ticks per box and 21 overall, the ordinary policy first checks A and B. If the count is 1 and the total 4, go to E. Local count 2 implies A remains, 1 implies B. Base queries alone cannot distinguish those cases.

## Verification

`cases.tsv` gives packing time, deadline and action order. `base` orders A through E, close, floor, series and read. `reverse` reverses all nine IDs while preserving costs and replies. The 40 paired cases vary packing times and deadlines and cover silent guarantees, required observations and impossible guarantees.

The independent judge works from original registrations and collected boxes. For a fixed question limit, enumerate legal pickups and informative queries, minimizing the maximum remaining duration over replies. Collection is monotone and queries are single-use. Skip uninformative stationary queries to save one tick and strictly reduce questions at that node. The last column prohibits en-route queries.

| Packing ticks | 0 | ≤1 | ≤2 | ≥3 allowed | Base only |
|---|---:|---:|---:|---:|---:|
| 2 | 22 | 21 | 20 | 19 | 20 |
| 3 | 27 | 25 | 23 | 21 | 23 |
| 4 | 32 | 29 | 26 | 24 | 26 |

Run `python3 -B tests/practice43/confirm/confirm3/judge.py` with `build/goodboy` or override `GOODBOY`. The standard-library checker cleans up temporary controllers. At each query it recomputes the minimum for the remaining time and breaks ties by ID. It constructs canonical transcripts from registrations, gives only replies to the program and checks every action, query and terminal status.

No baseline case exhausted capacity. Six exited 3. All 340 controller paths for the 34 feasible cases matched. Reversed pairs share a domain.
