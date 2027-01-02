# Two-axis aperture after a power loss

An optical instrument has two independently limited shutters. A power loss leaves the horizontal and vertical axes at unknown marks anywhere on their tracks. Each panel button issues a fixed two-axis displacement. Mechanical stops absorb excess movement separately. The button sequence cannot depend on position. It must bring every initial state to the same specified opening. Choose the shortest feasible sequence, breaking ties in panel order.

Six panels have four targets each, in the order of `RIGS` and `generate` in `make.py`. Marks start at zero. Buttons are a, b and so on in their listed order. In `cases.txt`, the two axes have separate ranges of state IDs with A horizontal marks and B vertical marks. Every horizontal start must reach x and every vertical start must reach y. In `pairs.txt`, a single dial numbers each cell i × B + j. Every starting cell must reach x × B + y. The representations have A + B and A × B states respectively. Even the number of distinct target IDs changes.

## Equivalence of all button sequences

For any word w let f and g denote its effects on the horizontal and vertical tracks. A starting cell (i,j) on the joint dial ends at (f(i),g(j)). This follows by induction on word length. The empty word leaves both axes in place. Every additional button acts through independent pulses and stops. Thus every (i,j) reaches (x,y) exactly when all i reach x and all j reach y. The reverse direction needs only that both tracks are nonempty. The two sets of feasible words coincide, preserving infeasibility, shortest length and lexicographic order. The proof fails if the axes can obstruct one another.

## Generation and checks

Run `python3 -B make.py` in this directory. Outside the repository, set the environment variable `ROOT` to the project root. Original, variant and answer files contain 24 aligned rows each. The `reference` function in `tests/experience43/judge.py` ran only on the original inputs and returned 20 exact shortest words, 4 infeasible cases and no unknowns. Initially the fifth panel had only its first four buttons. The evaluator returned unknown for rows 19 and 20. Adding a reverse differential button uniformly for all four targets on this panel retained every task position.

No learner execution or performance informed selection. The author had prior knowledge of some experiment mechanisms and earlier maps. Other tasks, the current implementation and experimental results were unavailable during generation.
