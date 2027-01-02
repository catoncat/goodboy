# Choosing an experiment from observed failures

Run these from the repository root with a built kit.

```sh
build/goodboy run examples/groups.boy -- a b c d e f < tests/world/group/opening.in
sh tests/world/group/check.sh
python3 -B tests/world/group/pulses.py build/goodboy
```

[Groups](../../../examples/groups.boy) takes one bit string per named attribute, followed by the bits for an observed event. Each block describes another layout of the same ring. Supply 1–64 names and 2–1,024 positions. Names only label the output. Replace the event bits with `?` to request masks without training. A 1 predicts absence. A 0 leaves the outcome open.

For each column the program tries both values at self and the presence or absence of another holder within every possible radius. A rule must cover two positions in at least one layout, have no counterexample and have at least one observed event somewhere in the data. Forecasts maximize the number of covered positions across layouts and prefer self on ties. A single contrary observation eliminates a hypothesis. Finite observations cannot prove a permanent restriction.

## Two ways to ask

Send `!` after a block. Keep all maximum-coverage rules before the self preference. For each move of one occupied cell to an empty position in the same column, consider untouched positions where all leaders predicted absence. Score each position by the number of unordered pairs of leaders that now disagree. Report the first best move per tied column, with its score and the positions to watch. A [direct recount](recount.boy) checks these scores by evaluating every pair again.

Send `!!` to also challenge a single remaining leader. Keep the watched positions' predictions fixed. Maximize the number of other radius tests on the edited column that change there. Each change of one step in nearest-neighbor distance crosses one radius. Use one highest-scoring move. Both modes decline an experiment with zero score.

## Delta

The [adapter](trial.boy) runs the [same rules](../../../examples/delta.boy) for 96 days from seed 1. The six bits per row record positive coin, field, oven, grain, loaf and credit. The event is acquiring skill. All row numbers below start at zero.

In the opening, owning a field and starting with grain pick out the same eight people. Eight explanations tie before the preference for self. The program proposes moving the field or the grain from 0 to 7. Both trials watch rows 5 and 10. Both people learn only when the field moves. Refit on all three layouts and the sole leader predicts absence when there is no other field within four places. If the grain trial runs first, the program still proposes the field trial.

The test issues both forecasts before observing either new result. Each entry gives wrong predictions of absence divided by the number made. In both layouts the new predictions match the exact masks returned by `stays_zero` using the world rules. Only the separate check has access to those rules.

| Fields | Ownership alone | Starting grain alone | After both trials |
| --- | ---: | ---: | ---: |
| 0, 1, 14, 19, 23, 24, 27, 33 | 5/8 | 8/8 | 0/6 |
| 0, 10, 15, 20, 25, 30, 35, 39 | 3/8 | 2/8 | 0/6 |

Hide the field column and the learner selects distance to the credit bit. It gets 2/2 and 1/2 wrong. The good result depends on the supplied observations, ring geometry, candidate tests and permitted edits. This comparison does not establish the best way to pick a destination.

## A single misleading leader

The [second simulator](pulses.boy) starts four pulses on a 16-position ring. For three ticks they travel on two rails in opposite directions. A tap latches if exactly one rail is active. Simultaneous pulses keep traveling. The [judge](pulses.py) checks the simulator independently by indexing the opening, tries all 48 one-move layouts and grades each refit on the remaining 1,771 layouts. Each refit gets one experiment. The learner sees one anonymous input column and the latch bits.

Starting from equally spaced pulses, the only leader predicts silence at distance greater than one. The tie-only policy abstains. Of 15,600 predictions, 10,960 are wrong. This failure motivated the single-leader policy, so the simulator is development evidence.

The new policy moves 0 to 6. Taps 4 and 8 both fire despite the forecast. The remaining rule uses distance greater than three. All 3,260 predictions are correct, leaving 2,124 silences unidentified. All eight highest-scoring moves succeed, as do 40 of the 48 possible moves including the first legal move. All eight score-two moves fail and all eight score-zero moves work. Score does not order the moves reliably.

When coincident pulses also set the latch, the original policy already asks a question. Both methods choose the same move and all 48 moves work. Neither experiment establishes an advantage over the first legal move.

See [observation limits and controls](controls.md) for a census of moves, a second learner and counterexamples.
