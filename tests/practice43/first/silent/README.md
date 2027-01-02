# A darkroom gantry with no readings

On an n × n grid from (0,0) at top left, x grows right and y down. After a power cut the head may be anywhere on the north or west edge, giving 2n−1 starts. Reach (n−2,n−2). Each step moves one cell or stays at the boundary. Avoid drains (1,⌊n/2⌋) and (⌊n/2⌋,2) for every possible start. There is no feedback, even at boundaries.

Sizes 5, 6, 7 and 8 pair orders 0123 (east, south, west, north) and 3210 (reverse) at the tightest deadline and one tick short. The 16 cases take size, deadline and order. Order affects ties only. Sizes and permutations were fixed in advance.

Run `python3 -B oracle.py` here. Independent breadth-first search visits each possible position set once without a planner. Shortest lengths are 12, 15, 18 and 21. Only at those tight deadlines must the first shortest path in ID order match the planner step by step. Pass a compiled solver with `python3 -B oracle.py /path/to/synth` to check exit status and emitted actions. Eight baseline cases lacked a guarantee and eight matched exactly. This checks source and excludes standalone runtime.
