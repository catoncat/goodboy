# Independent task set 1

One button sequence must produce the required result from each specified start. Choose the shortest sequence, breaking ties alphabetically. Each input line gives the number of states n, the number of actions m, then m action tables of length n and one target table of length n. State IDs are randomly reassigned. A target of n leaves that start unconstrained. The solver receives numeric tables only.

## Tasks 1 through 20 · Coating marked cubes

A fixture holds a cube with marked faces. Its 24 spatial orientations and two optical coating states yield 48 states. The station can turn the cube by 90, 180 or 270 degrees around fixed axes. A sensor checks whether the upward mark belongs to an allowed set. A match triggers a pulse that toggles or sets the coating. Devices differ in axes, angles, mark sets and pulses.

The task is to shorten a previous control sequence while preserving its net effect on a collection of inputs. Negative cases use only toggles, reverse the required coating outcome for one additional start and retain requests for which exhaustive traversal finds no common solution. Of the 20 cases, 16 are feasible and 4 infeasible. Positive solutions have shortest lengths of 4 to 8. Full transformation traversal handles 128 to 12,288 distinct mappings.

## Tasks 21 through 40 · Pixel brightness calibration

A camera applies the same discrete brightness transformations to every gray level. Operations are drawn from fixed shifts, inversion, contrast scaling, quantization, quadratic tone curves and clipping. Every step quantizes immediately and keeps brightness within the sensor range. Cameras have 12 to 40 gray levels. Some input levels have no target.

Each primitive is nondecreasing or nonincreasing. Every composition retains one of these properties. Negative cases require the middle of three specified inputs to exceed both neighbors strictly, which is impossible. Of the 20 cases, 16 are feasible and 4 infeasible. Positive solutions have shortest lengths of 4 to 8. Full transformation traversal handles 388 to 12,009 distinct mappings.

## Sampling and independent checks

Each group uses cycles of five. The first four derive targets from random sequences of 5 to 11 steps, then discard the sequences. The fifth introduces an inconsistent calibration request. Each group includes 13 tasks with partial constraints. For each index independently generate candidates and keep the first one decidable within 16 levels and satisfying the required full-mapping traversal size. The five positions require at least 100, 350, 800, 1,600 and 120 distinct mappings respectively, with an upper limit of 14,000. Counts include the identity and first matching mapping. The independent public evaluator solved every accepted task and replayed each positive answer from each specified start. No results were unknown.

The generator uses only the Python standard library. Run `python3 -B make.py` to print the contents of `cases.txt`. From the repository root, `python3 -B tests/experience43/judge.py tests/invariant43/held1/cases.txt` reproduces `answers.txt`. In this directory run `shasum -a 256 -c READY` to check the four files.

The internal task author had project context and used the public `judge.py`. Generation excluded the tested implementation, other task sets and evaluation data. The full-mapping size filter and repeated structure within each family limit generalization. This was an internal evaluation.
