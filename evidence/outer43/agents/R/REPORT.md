# Testing whether backward search is possible

First identify which inputs predict each column, then ask whether all predecessors are cheap to enumerate. For each action, individually permute the six columns x+i·y modulo seven. The 49 rows cover every pair. Fit affine functions, test against remaining rows and try unary tables, selectors choosing another column with slope and intercept, and quadratic polynomials. Add independent and dependency-guided challenges per action for 255 probes total. Any pair of columns interpolates all 49 rows. For unknown outputs retain observations, probe endpoints and ten independent points during the task and accept only a unique surviving binary table. Also try subtracting one input and fitting the residual.

For public world 2 action 0, the first affine prediction at (5,5,1,2,1,3) was 3 against 1. A replacement used column 0 to select a multiplier for column 5. Both anchor (2,1,2,5,0,2) and challenge (2,0,3,1,3,2) produced 4 in column 0. The action touched only columns 0, 2 and 5. Enumerating 343 inputs recovered every predecessor, including multiple solutions.

Local tables, invertible affine elimination and unary inverse permutations support bidirectional layered search, expanding the smaller side. If inverses are missing, simulate forward. Incomplete models mix known edges with real queries and rank by depth plus twice the number of differing coordinates. Replay candidates with real probes and within-task caching. Rare branches and high-order interactions can escape finite testing.

Each row has 24 tasks. Queries include discovery. Cold mode relearns during each task. Forward-only keeps the model, disables reverse search and applies a forward work limit.

| World | BFS | Cold | Matched | Queries cold / matched | Forward only |
|---|---:|---:|---:|---:|---:|
| Public 0 | 1 | 24 | 24 | 6283 / 418 | 13 |
| Public 1 | 0 | 24 | 24 | 6300 / 435 | 16 |
| Public 2 | 1 | 24 | 24 | 6264 / 399 | 20 |
| Public 3 | 12 | 24 | 24 | 6227 / 362 | 24 |
| Internal 4, pair increments | 6 | 24 | 24 | 7656 / 1791 | — |
| 5, quadratic increments | 5 | 24 | 24 | 6257 / 392 | — |
| 6, triangular affine | 0 | 24 | 24 | 6282 / 417 | 6 |
| 7, binary table plus third-column cube | 6 | 14 | 22 | 8857 / 4030 | — |

Both public conditions scored 96/96. Queries fell from 25074 to 1614. Forward only scored 73/96, partly affected by the work cap. World 7 never acquired a full model. Probes saved on relearning allowed real search to solve 8 extra cases. Unknown worlds carry no guarantee. Largest snapshot was 4879 bytes. The slowest local group took about 0.154 CPU seconds, excluding isolated communication.
