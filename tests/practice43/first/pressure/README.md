# Returning a lost warehouse cart

After a power cut the cart knows north and the map but only a set of possible locations. Each cardinal move takes one tick. Walls and shelves silently block motion. A one-tick range check reports the number of blocked neighbors, without directions. Stop at the charger. Passing over it does not lock the cart.

Each 33-byte argument starts with a two-digit deadline and five actions in ID order (N, E, S, W, R for range). Character eight marks the charger, A through Y in row-major order on a 5 × 5 grid. The last 25 characters encode floor `.`, shelf `X` and possible starts `o`. Outer edges are walls. Guarantee arrival from all starts, minimize worst-case range checks, then use the earliest ID locally.

Seven layouts have six cases each and the eighth has three, totaling 45. Include deadlines one tick short and paired reordered actions. Start counts range from 3 to 10. Baseline capacity excluded larger layouts or deadlines. Learned performance played no part in selection. The cases share one domain.

The oracle enumerates reachable coordinate sets within the deadline. For each observation limit it solves shortest times backward over silent moves. A reading costs one plus the slowest reply in the previous layer. Each informative reply shrinks the set, so at most initial size minus one layers suffice. Recover ties from these tables and check every action and final stop without sending coordinates.

Run `python3 -B tests/practice43/first/pressure/judge.py`. Set `--goodboy` or use `--solver` for a compiled planner accepting one argument and emitting Goodboy source. The judge uses the standard library and both planner and products run natively.

The baseline matched the oracle. Eight cases were infeasible and 25, 4, 6 and 2 required worst-case counts of 0, 1, 2 and 3. All 235 replays across 37 plans passed.
