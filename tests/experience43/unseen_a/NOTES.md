# Transfer suite A

Run `python3 -B make.py` here. Each of the 36 independent rows contains only a button table and target, with no header, labels or generating sequence. The standard-library generator uses an independent random bijection on state IDs and shuffles button order separately. A fixed seed makes the input reproducible.

| Rows | Task | Target |
|---|---|---|
| 1–12 | Tray feeder | Route every original slot to a specified position. Cuts, local reversals, interleaving and occasional full reversal are permutations. |
| 13–24 | Instrument calibration | Reproduce a curve on tested inputs using saturating offsets, rounded gains and discrete calibration modes. Value n marks an unconstrained input. |
| 25–36 | Lost cart | Broadcast one sequence of directions to reach the same charger from every legal start. Shelves block motion and wall hits leave the cart in place. |

The first two families derive reachable targets from undisclosed, potentially nonminimal sequences. Geometry and charger were sampled independently for the third. Row 26 has three cells disconnected from the charger and is impossible at any depth. All other 35 rows are reachable. The generator contains no enumerator or budgeted solutions.

Independent breadth-first sampling started from the identity vector, expanded by button ID and counted each newly found vector through the target. Counts ranged from 61–8,671, 151–12,415 and 122–12,001 respectively. Sampling avoided trivial and very large cases. Within-family structure limits claims about independent worlds.

Frozen output is 8,532 bytes with SHA-256 `b0e1abdd81343f437103e7a635cb1a6dea8cba1f234529a4110d701613c5976d`.
