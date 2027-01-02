# Finite-world evaluation W

In Python 3.9+ use `from worlds import world`. Only the standard library is required.

Each call to `T = world(i)` for i in 0, 1 or 2 returns a fresh two-dimensional list. `T[b][s]` is the reading after pressing button b at reading s. Buttons range from 0 to `len(T) - 1`, readings from 0 to `len(T[0]) - 1`. The initial reading is 0.

Verify the source with `shasum -a 256 -c freeze.sha256` here. See `validation.txt` for full results. The evaluator keeps source, tables and mappings private. The learner sees independently relabeled readings and buttons and an experiment interface.
