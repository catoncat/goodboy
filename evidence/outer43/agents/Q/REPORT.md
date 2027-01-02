# Testing inductive assumptions in unfamiliar worlds

Local action expansion depends on predicting outputs from few inputs. A fixed candidate language leaves dependencies, coefficients, branches, tables and invertibility to be discovered per world. No general guarantee applies.

## Discovery

For each action, take 49 states from six distinct slopes over the field of seven elements with independent symbol permutations. Every pair of columns covers all 49 value pairs. Test affine, quadratic and single-column-gated affine copies per output. Then consider pairs determining the output or its change relative to the original.

Every pair can perfectly interpolate these probes. Retain all explanations. Of 24 fresh candidates choose the input maximizing the number of disagreeing prediction pairs. Eliminate refuted candidates. Discovery allows two additional probes per action, with more during tasks. When no table discrimination is needed, use the probes to test the fit.

On internal world 4, action 0 at (5,3,4,6,6,5), the columns 0 and 2 table predicted first value 4 against 5. This left 2 of 25 explanations. At (1,0,4,0,6,5), the columns 3 and 4 table plus the first input predicted 3 against 2, leaving one. Inspect with `explain`.

## Planning

Enumerate local graphs for actions touching up to three columns and preserve all preimages. Eliminate affine equations with at most two free variables. Some triangular dependencies invert incrementally. Expand reversible actions backward and fully predicted actions forward. Replay joined routes with real probes. On failure use remaining probes for breadth-first search. Without reliable reverse edges search can only proceed forward. Unknown outputs, complex branches and rare exceptions can distort or prevent modeling.

## Results

Each row covers 24 tasks. Parentheses include all probes, including discovery. Cold starts use the same learner within each task.

| World | Queue | Cold | Matched |
|---|---:|---:|---:|
| Public 0 | 1 | 24 (6283) | 24 (418) |
| Public 1 | 0 | 24 (6300) | 24 (435) |
| Public 2 | 1 | 24 (6264) | 24 (399) |
| Public 3 | 12 | 24 (6227) | 24 (362) |
| Internal 4, random pair | — | 24 (6360) | 24 (495) |
| 5, global affine | — | 24 (6260) | 24 (395) |
| 6, conditional coupling | — | 24 (6568) | 24 (703) |
| 7, pair displacement | — | 24 (6344) | 24 (502) |
| 8, comparison gate | — | 24 (6440) | 24 (575) |
| 9, pseudorandom | — | 0 (9480) | 0 (9471) |

Public queries dropped from 25074 to 1614 with unchanged accuracy. The per-task budget allowed full relearning. These public and internal cases were development data, independent of the held-out evaluation. Group CPU ranged from about 0.01 to 0.44 seconds. Largest measured snapshot was 2969 bytes. See the development record for commands.
