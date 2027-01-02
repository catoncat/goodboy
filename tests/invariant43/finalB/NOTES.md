# Independent check B · Order workflow migration

An order records payment, preparation, review, delivery, invoicing and notification in separate fields. A new system stores some fields in pairs and assigns an independent identifier to each joint state. During migration one command acts simultaneously on multiple fields. A field in the designated source state moves to another state and otherwise stays unchanged. Fields do not inspect one another. All must receive the same sequence of commands. Find the shortest sequence that corrects every specified state, breaking ties by lexicographic button order.

The original lists states and migration targets for individual fields. The paired version uses joint fields. Button order stays fixed within a pair. Each version independently renames its states. The joint version has more states and fewer constrained starts. Only the transition table and numeric targets are visible. The solver does not receive the command generation process or the composition of the fields.

## Equivalence for every command sequence

Represent a joint state by a vector x. For each command and field, applying the command to x and then projecting the field gives the same result as projecting first and applying the command to that field alone. The empty sequence acts as the identity. Induction extends the property to every length. The script also checks it directly for each joint state, command and coordinate.

Each original field has designated starts and a target for each. To limit redundancy, the joint version pairs the lists of starts in order and cycles shorter lists as necessary. Each column covers exactly the required starts for its field. Each target tuple contains the corresponding original target in every coordinate.

If a word satisfies every single-field requirement, it satisfies every coordinate of every joint tuple. Conversely, each single-field requirement occurs in at least one joint tuple, so satisfying all joint tuples implies all original requirements. The proof covers the empty word and arbitrary lengths without enumerating every combination of starts. Both versions therefore have identical accepted words, shortest solutions, lexicographic ties and infeasibility. An independent author supplied this rewrite. The test does not show that the program invented it.

## Selection and reproduction

Feasible inputs have six fields with three or four states each, five to seven actions and targets generated with random sequences of 7 to 11 steps. Smaller infeasible inputs have three fields of three states each and three or four actions. The first field requires a cyclic shift on every state. Every nonempty word merges two states on its first step and cannot separate them again. The empty word also fails.

An independent breadth-first search of complete mappings controls task size. In ascending seed order, keep the first 20 feasible cases with a shortest length of at least 5 and 1,000 to 23,000 mappings discovered by the first match. Keep the first four negatives exhausted within 16 levels with closure sizes from 90 to 24,000. Counts include the identity and any final matching mapping. The initial version with fewer constraints produced small cases under the same traversal. The revision uses six fields and allows some commands to leave individual fields untouched. The script fixes the selected generation indices. Selection used no performance information from the tested tool. Place an infeasible case after every five feasible cases, giving 24 pairs within one business structure.

Run in this directory with `JUDGE` pointing to `tests/experience43/judge.py` in the repository. The script independently traverses tuples of constrained starts and requires both sides of each pair to have identical answers. The shared evaluator separately checks all states. The files `cases.txt`, `pairs.txt` and `answers.txt` contain aligned originals, rewrites and independent answers.

```sh
python3 -B make.py
python3 -B "$JUDGE" cases.txt | cmp - answers.txt
python3 -B "$JUDGE" pairs.txt | cmp - answers.txt
```

This internal test shares project context with earlier task and boundary tests. The new inputs were designed independently and verified with the public evaluator. The current implementation, other task sets and measured results did not inform generation.
