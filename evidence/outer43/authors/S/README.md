# Unfamiliar worlds S

The external evaluator counts queries. A solver gets only the single-step interface. All source, verification artifacts and route-generation records stay with the evaluator.

In Python 3, import `from worlds import step`. For worlds 0, 1 and 2, `step(world, state, a)` maps a six-tuple of integers 0–6 and action 0–4 to a new tuple. The caller supplies legal inputs. The function is deterministic, stateless and independent of external data.

Each world permits 256 initial probes, followed by 384 per task. The generator samples each starting component uniformly, chooses a uniform length from 5 through 10 and applies independent uniform actions with replacement. Only the endpoints reach the solver. The judge replays any proposed sequence of at most 16 legal actions. The hidden walk proves reachability. It need not be shortest and coincident endpoints are possible.

## Mechanisms

- **0** permutes inputs over the field of seven elements and applies two staggered shear layers. The first updates three alternating positions. The second uses neighboring updated values to change the rest. Both layers are reversible. Translation breaks naive linear superposition. Subtracting the image of zero restores the affine identity.
- **1** applies a position permutation and a common symbol permutation. The multiset of multiplicities survives. Counts of specific symbols, equality positions and numerical order may change. Short cycles, different orbit sizes and repeated values affect observability.
- **2** exchanges two triples. The retained triple produces three cyclic neighborhood offsets, each a pairwise modular sum followed by a nonlinear seven-entry substitution and drift. The other triple adds these offsets componentwise. Retained values determine the offsets and allow reversal. A neighboring value can change the effect of the same increment.

## Checks

```sh
shasum -a 256 -c freeze.sha256
nice -n 10 python3 -B verify.py
```

`validation.txt` contains fixed-seed output. Exhaustive checks cover types, ranges, repeatability and bijectivity of each action. There are 15 regression vectors. A further 128 state pairs per action test two structural hypotheses. Each world uses six length strata of 256 samples each. The short-route check records endpoint sets for zero through three actions, at most 156 endpoints. A hit rate of one quarter or more fails this degeneracy screen. No routes are retained. No solver was used to estimate success under the probe limit.
