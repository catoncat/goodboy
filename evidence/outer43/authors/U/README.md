# Unknown operations U

The external evaluator counts queries. A solver gets only the single-step interface. All source, verification artifacts and route-generation records stay with the evaluator.

In Python 3, import `from worlds import step`. For worlds 0, 1 and 2, `step(world, state, a)` maps a six-tuple of integers 0–6 and action 0–4 to a new tuple. The caller supplies legal inputs. The function is deterministic, stateless and independent of external data.

Each world permits 256 initial probes, followed by 384 per task. The generator samples each starting component uniformly, chooses a uniform length from 5 through 10 and applies independent uniform actions with replacement. Only the endpoints reach the solver. The judge replays any proposed sequence of at most 16 legal actions. The hidden walk proves reachability. It need not be shortest and coincident endpoints are possible.

## Distinguishing the worlds

- **0** permutes coordinates over the field of seven elements and applies two affine rounds. Each preserves half the coordinates and can be undone. The second uses fresh values from the first. A one-coordinate change can affect multiple outputs, but the output difference for a fixed action is independent of the starting point.
- **1** rewires six positions and permutes symbols with different cyclic offsets at each output port. This preserves Hamming distance. Equal inputs need not yield equal symbols across ports. Repeating action 0 twice cancels it. This fails for some other actions.
- **2** pairs positions i and i+3 as low and high digits of three numbers modulo 49. Two control digits determine a signed increment to another number. The control stays fixed, making the translation reversible. Carries, borrows, digit products and an extra offset when the digit sum reaches 7 break independent-digit models. Some actions commute and others do not.

## Verification

```sh
shasum -a 256 -c freeze.sha256
nice -n 12 python3 -B -S verify.py
```

`validation.txt` records results. Exhaustive checks use byte arrays over 117,649 inputs per action to test types, range, collisions and coverage. Fixed samples check repeated calls, action order, output distances for neighboring inputs and affine identities. A missing sampled counterexample is inconclusive.

All worlds share sampled starts and actions, with 100 tasks for each length from 5 to 10. Group targets by the earliest match among zero- to three-step endpoint sets. Another 12 starts measure distinct endpoints at exactly five steps. No routes are stored.

| World | Within three steps | Share | Mean distinct five-step endpoints, max 3125 |
|---|---:|---:|---:|
| 0 | 1 / 600 | 0.17% | 3078.0 |
| 1 | 18 / 600 | 3.00% | 2791.2 |
| 2 | 18 / 600 | 3.00% | 1170.1 |

These figures screen short tasks and duplicate action effects. They do not measure solve rates or shortest distances of four or more. The manifest covers only `worlds.py`.
