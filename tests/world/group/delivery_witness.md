# The experiment the eight probes cannot make

Goodboy's binary learner, the ordinary barrier analysis and a realized
history answer different questions. Compare all three on the 40-site Delta
and Delta Union programs at 60331cc. All indices below start at zero.

```sh
make -s -j1 kit
python3 -B tests/world/group/delivery_witness.py build/goodboy
python3 -B tests/world/group/delivery_questions.py build/goodboy --pairs
```

## What evidence could change the learner's mind?

Only the opening masks and the 40 responses of the original analysis are
visible during training. Each of the six switches at each site has the
value used by [the adapter](channels.boy). Only a positive opening claim of
permanent zero counts as a proof. Every other result is open.

* The [census](delivery_questions.py) tries every one-site mask in both
  towns at every site. All 40 × 64 inputs give identical 40-bit responses,
  including the repeated empty opening. Changing the ordering of these
  tests or repeating them cannot distinguish the two rule sets.
* The optional `--pairs` check tries all 28,080 ways to put one switch at
  each of two different sites. Every response still agrees.
* Put a field at site 25 and two coins and an oven at site 26. This uses
  three switches. Delta proves 25 cannot learn. Delta Union leaves 25
  open. The preceding enumeration proves three is the minimum number
  of switches for a distinguishing observation under this protocol.

The three-switch question distinguishes the analyses. It does not produce
a trained resident in the 96-day execution below. The sites and switches
were selected after investigating a failure. This makes the example a regression test.
An independent test of a question proposer needs fresh rules.

## Does anybody actually learn?

The [replay](delivery_witness.py) freezes forecasts from the original eight
probes before [executing](delivery_play.boy) the 24 synthetic test openings.
The same opening flags are checked again with larger history buffers.
Of 960 site queries, the learner makes 43 claims of absence unsupported by
the analyzer. Three are contradicted by observed learning under `settle`
and five under `advance`. These sets overlap. The rest are inconclusive.
The original bounded planner sometimes clips its search. A realized path
still refutes impossibility.

| Layout | Actor | Day of first skill with settle |
|---:|---:|---:|
| 1 | 33 | 38 |
| 11 | 25 | 19 |
| 15 | 30 | 30 |

Delete opening switches from layout 11. Leave site 21 with two coins,
site 25 with a field and two loaves, and site 26 with two coins, an oven
and two loaves. Nobody else has anything. The frozen filter predicts
absence for 25 in all 64 subsets of these six switches. With all six,
site 26 orders from 25 on days 6 and 14. Site 25 delivers to 26 on days
10 and 18, gaining two shifts, and learns on day 19. The other 63 subsets
produce no skill for 25 by day 96 under this schedule. This proves minimality under
deletion for that outcome. Global minimality remains unknown.

Raise only the per-search limit from 180 to 4,096. No search clips on
any of the 64 executions. The same five actions occur on the same days,
and only the full opening produces a skill for 25. These are controls
for one scheduling policy and a finite horizon. Nothing in these runs
promotes a statistical forecast to an impossibility proof.
