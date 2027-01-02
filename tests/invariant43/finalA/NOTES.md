# Ambiguous station codes on a sorting line

A remote controller selects preset switch configurations for a shuttle. Each button moves it one segment from the current station along the corresponding route. It may stay put if no route applies. Each configuration has one deterministic effect at each station. Positions describe alternative starting conditions of a single shuttle, so there are no collision constraints.

An old reader maps some codes to one station and others to two indistinguishable stations. A work order assigns destinations to several codes. One prerecorded sequence must reach the required destination from every possible starting station without further position readings. Different codes can require different destinations. Choose the shortest common sequence and break ties alphabetically.

## Equivalence of the two representations

Each station belongs to exactly one initial reading. The first table uses the 8 to 10 physical stations and assigns the target of each reading to every station it represents.

In the second table, a state is a set of one or two possible positions. Each switch configuration moves every member one step and removes duplicates. This cannot enlarge the set, so all nonempty singleton and pair sets suffice. They give 36, 45 or 55 states. Each reading now constrains one start, whose target is the singleton containing the destination. Other sets have no additional constraints and may occur as intermediate states.

The empty word leaves each initial set unchanged. Suppose that after a word, the second table holds exactly the set of endpoints reached from the corresponding candidate stations in the first. Appending one button applies the same switch table to each endpoint and preserves that relation. By induction, at any length the final set is the required singleton exactly when all candidate stations reach the specified destination. Conjoining this property for all required readings proves equality of accepted words. Both tables retain the same button order and independently shuffle state IDs.

Two words also produce identical complete mappings on physical stations exactly when they do so on sets. One direction follows by elementwise application. The converse follows by inspecting singleton sets. Searches deduplicating by complete mappings over all starts therefore have corresponding nodes. Mapping lengths, the number of initial constraints and the representation of intermediate merges differ substantially. This gives no general speed ordering for other searches.

## Generation and verification

Run `python3 -B make.py` to generate line-aligned `cases.txt`, `pairs.txt` and `answers.txt` in the script directory. A random sequence of 5 to 11 actions using 3 to 6 switch commands produces candidate targets. Stations with the same destination can share a two-station reading. Remaining stations are individually identifiable. Some work orders omit readings. Retain only work orders with at least two two-station readings and two distinct destinations. In every fourth case, change the destination of one two-station reading. The changed requirement must be reachable on its own and infeasible together with the others.

Each index takes the first candidate in a fixed pseudorandom sequence passing the size filter. Breadth-first search counts distinct complete mappings from the identity through the first match or exhaustion. The four positions in a group have lower bounds of 180, 700, 1,800 and 350 respectively. All counts must be below 18,000. Keep cases decidable within 16 levels with positive solution lengths from 4 to 12. Complete mapping counts were cross-checked across the two representations.

The `reference` function in `tests/experience43/judge.py` checked all 48 inputs in 24 pairs. `replay` checked every feasible solution. Of the 24 pairs, 18 are feasible with shortest lengths 4 to 7. The other 6 exhaust without a solution and have answer `-`. Counts range from 210 to 11,399 distinct mappings.

This is one internally designed task family. The author had experience with earlier code review and task construction. Generation used only the existing independent evaluator, without access to the current learned artifacts, scores or training data. The system under test played no role in task selection. The 24 pairs provide neither external blind validation nor 24 independent domains.
