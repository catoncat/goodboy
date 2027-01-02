# Unknown operations V

The external evaluator counts queries. A solver gets only the single-step interface. All source, verification artifacts and route-generation records stay with the evaluator.

In Python 3, import `from worlds import step`. For worlds 0, 1 and 2, `step(world, state, a)` maps a six-tuple of integers 0–6 and action 0–4 to a new tuple. The caller supplies legal inputs. The function is deterministic, stateless and independent of external data.

Each world permits 256 initial probes, followed by 384 per task. The generator samples each starting component uniformly, chooses a uniform length from 5 through 10 and applies independent uniform actions with replacement. Only the endpoints reach the solver. The judge replays any proposed sequence of at most 16 legal actions. The hidden walk proves reachability. It need not be shortest and coincident endpoints are possible.

## Construction

- **0** performs a two-block Feistel update over a finite field. A three-factor product couples the action parameters and the state. The retained half uniquely determines how to recover the other.
- **1** sows counters around six circular cells. Empty the chosen cell, add one counter and distribute sequentially among the other five, skipping the selected cell. Counts are modulo seven. The total increases by one modulo seven. Distinct predecessors can merge.
- **2** combines adjacent base-seven digits, applies a multiply-add modulo 49 and restores digits in reverse order. All multipliers are units modulo 49. Carries cause value-dependent interactions. Disjoint edges commute.

## Verification

Run here to compare the output directly without overwriting the recorded report.

```sh
shasum -a 256 -c freeze.sha256
nice -n 15 python3 -B verify.py | diff -u validation.txt -
```

`verify.py` enumerates every state and action on one thread, checking types, ranges, repeated successors, fixed points and image sizes. Fixed-seed samples check replay consistency and find counterexamples to modular affine identities and commutativity. A sample without counterexamples cannot establish an identity.

Each world shares the same sampling sequence, with 256 tasks per length. The screen counts goals reachable in zero to three actions without storing paths. If any world reaches 10%, the check fails. This screens short cases without estimating the full shortest-path distribution or solver performance under the probe budget.
