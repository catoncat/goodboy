# Returning a library inventory cart

A cart travels around a one-way loop from an unknown station, moving one or two stations per tick. Express carts cannot be captured at skipped stations. Guarantee parking before the deadline without requiring confirmation.

Headerless `cases.tsv` gives N stations (3–32), second turnout B (1 to N−1), cooldown R (0 or 1) and deadline D (0–64 ticks). Stations start at zero. The shared turnout mechanism starts ready at station 0.

| ID | Command | Ticks | At command start |
|---|---|---:|---|
| 0 | `do coast` | 1 | Wait |
| 1 | `do divert` | 1 | Silently park a cart currently at the selected turnout |
| 2 | `do transfer` | 1 | Switch between 0 and B without capturing |
| 3 | `ask sector` | 1 | `east` if 2p < N at position p, else `west` |
| 4 | `ask service` | 2 | `local` for slow or `express` for fast |

For R=1 any divert requires at least one intervening command before reuse, successful or otherwise. Unparked carts advance modulo N at command end by speed times duration. Parked carts remain parked and answer `parked` to both questions. Either question counts once. Minimize worst remaining queries locally then prefer lower IDs.

For `5 2 0 5` both services stop at 0 within five ticks, so divert there five times. With six stations an express cart starting at an odd station never stops at 0.

## Independent checks

Use Python 3 standard library and a built Goodboy from the root. Memory is optional.

```sh
nice -n 16 python3 -B tests/refine43/sealed/sealed2/judge.py build/goodboy
nice -n 16 python3 -B tests/refine43/sealed/sealed2/judge.py tools/refine43/goodboy evidence/refine43/probe/paired.mem --plans
```

The oracle precomputes trajectories by absolute time, tracks uncaptured ones and increases query allowance until every reply branch covers the remainder. Captured carts can only add an immediately terminal parked branch. Recompute the minimum at each step with ID ties.

Compile `controller` once and replay each feasible start and service. Feed only actual replies via stdin and compare all commands, end markers and worst question counts. At each reachable query prefix test EOF, unknown replies and impossible parked replies for immediate exit 2. Infeasibility requires exit 3 before any command.

With `--plans` also invoke `plan` once per case. Check the first source line's question bound and deadline, compile independently and repeat replay and error checks. Infeasibility requires exit 3 without an output file. Count shared examples once. This tests behavior only.
