# Arranging a carousel sample rack without observations

Every slot holds one sealed sample box. A button moves boxes one position along a directed cycle and leaves the others in place. Cycles may intersect. The controller cannot inspect slot contents during operation and must provide the whole sequence at once. Each work order specifies a final slot for every box. Choose the shortest feasible word and break ties in button order.

Each of six devices has four work orders. In `make.py`, `fixtures` specifies the slot count, the number of boxes per marker group and the directed cycle of slots for each button. Buttons begin with a in listed order. In the order used by `goals`, the work orders reverse the slots, translate by two slots, interleave odd and even positions, or swap the endpoints. All cases were specified in advance. Some devices allow only three-cycles. Those generate only even permutations, making an endpoint swap impossible.

## Two representations

`cases.txt` tracks each box's slot and requires the complete target table. `pairs.txt` records groups. Several boxes share a marker and the observation gives the set of slots occupied by those boxes without any order. A box may carry multiple markers. A state is an unordered k-element set of slot IDs. Each button applies the same cycle simultaneously to its members. The table contains all possible k-element sets. Only a few original groups have targets. Other starts are unconstrained.

Initially every pair of boxes is indistinguishable. At each step choose the group separating the greatest number of unresolved pairs until all boxes have different marker combinations. Selection uses only the number of slots and group size.

## Proof for arbitrary button sequences

Each button is bijective. Every word induces a permutation P of the original slots, with the empty word inducing the identity. Composing the button actions shows that the group reading for any initial set S is P(S). Let T be the requested permutation.

If P equals T, every group passes. Conversely, suppose P(S) equals T(S) for every selected group. Applying P followed by the inverse of T yields a permutation U that maps each selected group to itself. By bijectivity, elements outside each group must remain outside it. Every initial slot i and its image U(i) therefore have the same combination of markers. All combinations are distinct by construction, so U(i) must equal i for every slot. Hence P equals T.

Both representations accept exactly the same words, preserving infeasibility, shortest length and lexicographic order. The proof depends on buttons never merging positions and on all pairs of boxes having distinguishable marker combinations.

## Generation

Run `python3 -B make.py`. When working in a standalone directory, set `ROOT` to the project root. The rows of `cases.txt`, `pairs.txt` and `answers.txt` correspond. The `reference` function in `tests/experience43/judge.py` ran on originals only, finding 17 exact shortest words, 7 proven infeasible cases and no unknowns. Selection used no information from the current learner or its performance.
