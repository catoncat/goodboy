# Remote proofing of a bilingual cover

The active font version is unknown. Each possible version gives two initial line widths on a 0–7 scale. Both must reach 3 or 4 before printing. There is no need to identify the version.

Adjust tracking by one on either line or both, staying in range. An overflow lamp reports only whether one line exceeds 4. These operations take one tick. Auto-fit sets a line to 3 in its specified time and permits further adjustment. Guarantee the deadline for all versions, minimize worst-case checks, then prefer the earliest command.

Each `cases.tsv` row concatenates one argument.

- Two decimal deadline digits and one auto-fit cost digit per line, top first.
- A for original command and reply names or B for opaque names.
- Ten digits giving command order. 0/1 decrease/increase the top, 2/3 the bottom, 4/5 both, 6/7 inspect top/bottom, 8/9 auto-fit top/bottom.
- Each remaining pair gives one possible version, top first.

Groups start at rows 1, 7, 13, 20, 29 and 35. Their first six rows give one tick short, tightest feasible, renamed, renamed and reversed, relaxed, and relaxed reversed. Rows 19, 26, 27 and 28 add intermediate deadlines. Group 2 needs no checks even at its tightest deadline.

Independent enumeration tests feasibility by increasing check limit and reconstructs optimal commands in declaration order for comparison with the original controller. Minimum deadlines by check limit follow.

| Group | 0 | ≤1 | ≤2 | ≤3 |
|---|---:|---:|---:|---:|
| 1 | 6 | 6 | 5 | 5 |
| 2 | 4 | 4 | 4 | 4 |
| 3 | 8 | 7 | 6 | 6 |
| 4 | 9 | 8 | 6 | 5 |
| 5 | 8 | 8 | 8 | 7 |
| 6 | 7 | 6 | 6 | 6 |

Of 40 cases, 6 require exit 3. Worst-case counts of 0, 1, 2 and 3 checks occur in 15, 5, 8 and 6. The baseline passed stepwise checks for 152 feasible versions. These paired variants form one family. Only baseline capacity and behavior were checked before evaluation.
