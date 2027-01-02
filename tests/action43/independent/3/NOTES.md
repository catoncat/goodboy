# Reset a four-sided stage column to the moon before curtain-up

## Problem

After a power cut, a scenery column behind the curtain stands in an unknown position. Face 0, the moon, must face the audience. Clockwise steps follow 0, 1, 2, 3, 0. Counterclockwise steps reverse that order. The motor wiring is either normal or reversed and stays fixed, giving eight initial conditions. The stage manager raises the curtain only on `done`. The deadline covers calibration alone. Even an already aligned column can turn away.

| ID and action | Ticks | Physical effect |
|---|---:|---|
| 0 · `rim` | 1 | Read `white` at 0 or 2 and `black` at 1 or 3. Unavailable after the guard falls. |
| 1 · `strobe` | 2 | Jog one actual step and report `cw` or `ccw`. Unavailable after a wide guard falls. |
| 2 · `turn` | 1 | Step in the motor direction without feedback. |
| 3 · `pawl` | 1 | Press the alignment pawl. Only position 3 has a notch, which pushes the column to 0. The first press permanently drops the guard even on a miss. Further presses remain possible. |

A narrow guard covers the rim. A wide one also covers the strobe window. The guard type is known in advance. The operator receives only the two readings above. Guarantee alignment for all eight starts within the deadline, minimizing the worst-case number of observations. Break ties by lower action ID.

## Predictions before running the tool

Independent enumeration of finite sets gave these minimum guaranteed durations in ticks.

| Guard | No observations | At most one | At most two |
|---|---:|---:|---:|
| Narrow | 15 | 10 | 8 |
| Wide | 15 | 11 | 9 |

Repeated checks of the wiring yield no new information. Every jog flips the color before the first pawl press, so repeated rim reads also add nothing. The rim becomes inaccessible after the press. Two informative observations suffice to check feasibility.

- At a fixed 8 ticks the narrow guard should permit a solution with two observations in the worst case. Widening the guard should produce exit 3 without a file. Allowing 9 ticks should restore feasibility.
- The narrow guard should fail at 7 ticks, need one observation at 10, and run silently at 15. Query actions have lower IDs and two-query plans remain feasible, so the test checks whether the tool can discard an earlier feasible plan to save observations.
- The wide guard should need two observations at 10 ticks and one at 11. Distinguish failures to guarantee alignment from capacity limits and other errors.

## Reproduction and results

From the built toolchain root run `sh tests/action43/independent/3/check.sh`. Override `build/goodboy` with `GOODBOY` if needed. The checker uses only the Python 3 standard library. To pass the problem directly to `plan`, try `-- 8 wide`. The default is 8 ticks with a narrow guard.

`judge.py` independently tabulates the successors of all positions and both directions in eight columns. It partitions the possible columns by actual reply. Silent actions produce one group. The remaining budget decreases at each step, allowing exhaustive minimization of worst-case observations over legal actions and replies, with ties by ID. Either wiring at face 0 permits stopping only when no other face remains possible.

The test covers each threshold and the tick immediately before it. Each feasible entry shows deadline → worst-case queries. Every deadline gets a separate generated file, passed alone to `release`.

| Guard | No guarantee | Two queries | One query | No queries |
|---|---|---|---|---|
| Narrow | 7 ticks | 8, 9 → 2 | 10, 14 → 1 | 15 → 0 |
| Wide | 8 ticks | 9, 10 → 2 | 11, 14 → 1 | 15 → 0 |

All 12 cases matched the predictions. Both failures exited 3 without output. Each of the other 10 programs ran on all 8 starting conditions, for 80 complete replays. Programs received only instrument replies. The checker compared every action, query, and final `done` as well as elapsed time and orientation. EOF and a reading from the wrong instrument were tested at every query and always produced exit 2. There were no capacity exits (4) or other unexpected failures. Temporary sources and binaries were removed with their test directories.

The clearest difference occurs with the narrow guard at 8 ticks. After white, the program immediately asks for the strobe. After black, it presses the pawl first and then asks. The wide guard blocks that second path. With the wide guard at 9 ticks, a black reading leads to a strobe before the pawl. Any known starting state could be aligned in at most three jogs. At 8 ticks the wide guard prevents a single policy from guaranteeing all eight outcomes using only visible readings.

## Scope

Wiring stays fixed, the drive never slips, and color readings are accurate. The checker enumerates all eight modeled cases and compares complete inputs and their prefixes. It does not measure real-time pipe flush latency. These small samples cannot establish search capacity or performance at scale. The objective ranks query count and action ID, so the program may use the full deadline.
