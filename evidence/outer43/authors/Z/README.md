# Intervention protocols Z

The six worlds are independent. Each protocol uses IDs 0, 1 and 2. The Python 3 standard-library module needs no file I/O, randomness or state across calls. The evaluator discloses only permitted observations.

## Navigation

`step(world, state, a) -> tuple` accepts a six-tuple of integers from 0 to 6 and action 0 to 4. The returned state can feed the next call directly.

The evaluator allows 256 initial probes per world followed by 24 tasks with at most 384 probes each. A random start and 5–10 random actions determine the goal. The evaluator counts queries, samples tasks and replays legal solutions of at most 16 steps.

## Transition prediction

`world(i) -> list[list[int]]` returns a fresh table. `table[b][r]` is the result of pressing button b at reading r. There are `len(table)` buttons and `len(table[0])` readings, both numbered from zero.

The evaluator independently relabels buttons and readings, using the same mapping for input and output readings. The learner can probe roughly 20% to 30% of the table. Predictions are assessed only on unseen entries.

## Validation

Run `shasum -a 256 -c freeze.sha256` here. `validation.txt` covers all single-step inputs, fixed-sequence replay, complete tables and reachability from reading 0. No solver, learning score or shortest-route distribution was part of validation.
