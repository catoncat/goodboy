# Remote presets for a two-axis camera

An operator must record one calibration sequence without seeing the camera's current orientation. The mount has discrete pan and tilt settings. Each button applies one fixed action to each motor. Actions include moving by a relative offset, returning to a preset, moving toward a setting, selecting an even setting, clamping to an interval and holding still. Relative pan moves may wrap around. Tilt stops at the endpoints. Each new axis setting depends only on that axis and the button. This models a controller without mechanical coupling between axes.

Each device specifies several initial poses and corresponding final poses. Find the shortest common button sequence. Break ties alphabetically and use `-` for infeasibility. The numeric input hides the directions, axis names and setting order.

## Equivalence of the two inputs

In `cases.txt` a state represents a full pose (x,y). In `pairs.txt` the state space consists of two disjoint sets, one for pan and one for tilt. State IDs are independently shuffled. Button order is the same. A constraint on a complete pose splits into two single-axis constraints. Identical duplicates are removed.

If a button applies f and g to the respective axes, it sends a full pose to (f(x), g(y)). The empty sequence preserves both components. If a word w produces (F(x), G(y)), appending that button produces (f(F(x)), g(G(y))). Thus for words of any length the complete result is the pair of results from the two axis representations. A full-pose constraint holds exactly when both component constraints hold. Their conjunction over all tests is preserved. Targets come from a single mapping per axis, so repeated constraints on the same axis cannot conflict. Both representations accept the same words, including the empty word, preserving shortest solutions, tie order and infeasibility.

Each command acts on both axes. Concatenating two separately chosen words need not work. The negative cases are feasible for each axis in isolation but have no common solution. The proof fails if either motor's behavior depends on the other motor's position.

## Generation, selection and verification

Run `python3 -B make.py` in this directory to generate three files aligned by line. In each group of four, the first three use random sequences of 5 to 12 buttons to generate full-pose targets. The fourth uses separate sequences of 3 to 9 buttons for the two axes and retains cases with no common solution. The first case in every group of five constrains all poses. Other cases constrain a random subset.

For each index retain the first candidate in a fixed generation order that passes a size filter. Breadth-first search tracks transformation vectors over all initial poses. Size is the number of distinct vectors discovered when the shortest solution is removed from the queue or the queue is exhausted. Minimum sizes for the four positions are 200, 650, 1,500 and 180. Reject candidates reaching 18,000 vectors or undecided at depth 16. Positive cases require 4 to 12 steps. Selection used no speed or success measurements from the system under test.

The `reference` function in `tests/experience43/judge.py` checked all 48 rows in the 24 pairs. The `replay` function executed every positive solution. All answers matched `answers.txt`. There are 18 feasible pairs with shortest lengths of 4 to 11 steps and 6 infeasible pairs. Full tables have 24 to 48 states, split tables have 10 to 14 states, and devices have 3 to 6 buttons. Size counts range from 183 to 11,718 vectors.

This family was generated internally after the learner was frozen. Earlier work on other tasks, edit correctness and resource accounting provided some knowledge of the algorithms. The frozen artifacts and current training outputs were excluded from generation. The 24 pairs are related variants from one family. They do not constitute 24 independent domains or external double-blind validation.
