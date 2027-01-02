# A six-frame film loop in a sealed cartridge

A restorer needs to stop an old projector with seam 1 in the calibration window. The cartridge hides the seam and frame numbers. Any of frames 0 through 5 may be visible, and either mounting direction is possible, for 12 starting states. The machine gives no signal when it starts aligned.

- With forward mounting, jogging right increments the frame number and jogging left decrements it. Reverse mounting swaps those effects. Frame numbers wrap modulo 6.
- Increasing the number costs one tick, decreasing it costs two. The drive measures time internally and reports neither step duration nor remaining time.
- A flash takes one tick without moving. This is the only feedback. A reflective mark gives `glint` and an unmarked frame gives `matte`.
- The final frame must be 1. The film may pass the seam and move away. Every path must meet the budget. Minimize the worst-case number of flashes.

## Predictions recorded before execution

| Reader and budget | Reflective marks on frames 0–5 | Prediction |
|---|---|---|
| `clear 15` | `001011` | Generate a plan. All 12 starts align within 4 flashes and 15 ticks in the worst case. |
| `masked 15` | `001010` | Cover only the mark on frame 5. Exit 3 with no file. |
| `clear 14` | `001011` | Remove one tick. Exit 3 with no file. |

With the mask, forward frame 1 and reverse frame 5 form a counterexample. After every jog the frame numbers are still negatives of one another modulo 6. Every flash returns the same reading. The durations differ and only the first start is initially aligned, but neither fact is public. Both cannot end at frame 1. Given either initial state individually, at most five ticks moving toward increasing frame numbers suffice.

With the clear reader, any number of jogs before the first flash leaves all 12 combinations possible. Either first reply still requires five distinct net displacements measured in right jogs modulo 6. Two more flashes distinguish at most four reply strings, so the worst case needs at least four flashes in total. Independent enumeration of finite action and reply prefixes predicted feasibility at 15 ticks and failure at 14. The problem source contains only physics and the goal.

## Reproduce

From the toolchain root, run `sh tests/action43/independent/1/check.sh`. The default executable is `build/goodboy`. Set `GOODBOY` to override it. The checker uses the Python 3 standard library and POSIX alarms. The script creates a temporary directory under the working directory and removes it on exit.

`plan` receives only `loop.boy` and the two arguments in the table. The sole source for `release` is the freshly generated standalone program. The checker reconstructs frame and time from accumulated left and right jogs and independently enumerates feasible public histories. It launches the executable separately for each start and sends a reply only after `ask flash`. Equal public histories must produce the same action.

## Results

Both the default and explicit `GOODBOY` invocations passed. All 12 clear-reader starts aligned within 4 flashes. Four used all 15 ticks. The checker tried EOF and unknown input at the first question and after each possible first reply. All six attempts exited 2. Both negative cases exited 3 without creating an output file.

Cells show flashes / ticks for this build. The checks allow any equally good path satisfying the same bounds.

| Mounting and starting frame | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| Forward | 3 / 13 | 4 / 13 | 3 / 14 | 4 / 14 | 4 / 10 | 4 / 12 |
| Reverse | 4 / 14 | 3 / 15 | 4 / 15 | 4 / 14 | 3 / 15 | 4 / 15 |

A deliberate mismatch ran the clear-reader program on the masked film by passing `strip=MASKED` to the checker's `play`. Forward frame 1 and reverse frame 5 both answered `matte glint matte glint`. The first aligned in 13 ticks. At 15 ticks the second received another right jog, which the checker rejected because it would take the total to 17. This also illustrates why internal drive timing must remain private.

## Scope

This covers six frames, fixed mounting, deterministic jogging, and noiseless readings. The program rejects unknown strings but cannot detect a plausible, incorrect reading. The independent enumeration covers only this small problem and does not measure capacity. The evaluation copy lacked a freeze manifest, so its exact internal version was not independently confirmed.
