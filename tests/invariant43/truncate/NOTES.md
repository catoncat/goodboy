# When longer words expose a difference

Run `python3 -B check.py ROOT MODEL` with the repository containing the original course and judge and the executable accepting `edit depth` and stdin. Every round uses the same 100 old exercises. Row numbers start at 1, state IDs at 0.

| Depth | All lengths equivalent | Witnesses | Shortest answer changed | Same shortest, different language | Unknown |
|---:|---:|---:|---:|---:|---:|
| 0 | 9 | 91 | 91 | 0 | 0 |
| 1 | 24 | 75 | 65 | 10 | 1 |
| 2 | 67 | 30 | 23 | 7 | 3 |
| 64 | 100 | 0 | 0 | 0 | 0 |

Compare acceptance for every word separately from equality of the shortest answer with lexicographic ties. Find the original shortest answer independently with full-vector BFS. Call `proof.prove` per pair with 60,000 registered states. A first distinguishing word after the original answer preserves that answer. A witness at or before it changes the answer. Replay every witness from all starts on both tables. Overruns remain unknown at depth 1 row 63 and depth 2 rows 15, 69 and 73. Independent all-length proofs establish the depth-64 results.

## Reproducible counterexample

Among equal-shortest counterexamples choose the deepest divergence whose complete layer fits in 100,000 words. Row 71 at depth 2 keeps `caaabba`. Across all 9,841 three-button words through length 8 both sides accept the same four. The first 23,066 words in length then lexicographic order agree. The next, `caaabacbb` of length 9, succeeds only on the original.

Start 2 requires target 1. Original trajectory 2 → 2 → 2 → 2 → 2 → 11 → 2 → 2 → 11 → 1. Rewritten trajectory 2 → 3 → 2 → 27 → 2 → 19 → 3 → 22 → 21 → 21. Starts 3, 10 and 14 also incorrectly reach 21. See the end of `course-check.txt` for both tables and all four trajectories.

Agreement on the shortest solution and all short tests cannot certify every future behavior. The witness leaves the shortest solution valid.
