# Independent task set 2

The internal task design used the existing evaluator interface and shared project context. New strategies, other task sets and solver scores were excluded from generation. The separation was internal to the project.

## Tasks

Lines 1–18 model gauge calibration. Each button applies a monotone calibration curve across the full range. Adjacent marks may merge, skip a level or retain their original spacing. Both ends may saturate. Composition preserves ordering and may irreversibly merge starts. Given starting marks and requested readings, find the shortest calibration procedure satisfying them simultaneously. The solver cannot see the true mark order.

Lines 19–36 model synchronous circuit switching. Exactly two or three of six or seven circuits are connected at a time, with no order among them. Each button rewires the set of connected circuits as a whole. A state is an unordered combination. Every action is reversible and preserves the intersection size of any two sets of circuits. One command sequence must implement the target wiring on several designated inputs. Negative candidates swap two outputs in a feasible target. The complete evaluator then determines whether the result remains feasible.

Every world shuffles its buttons and randomly names its states. The program sees the action tables and partial endpoints. At least five inputs are constrained and at least three are unconstrained. The random subset of constraints may contain dependencies. Feasible targets use a random common sequence of 5 to 9 steps. Answers must have minimum length and then be lexicographically first in action ID order.

## Sampling and reproduction

In ascending generation order, indices divisible by 5 are reserved for candidates with two outputs swapped. The remainder supply positives. Selection uses only full-mapping breadth-first effort and answer length. Keep tasks that reach the first match or exhaust the closure after discovering 160 to 19,000 distinct mappings, including the identity and any final match. Positive solutions must be at least 4 steps long. The calibration family takes the first 18 positives. No infeasible closure within the size range was found among the first 100 generation indices. The switching family takes the first 15 positives and 3 verified infeasible cases, interleaved by index. The retained indices in `make.py` serve only to reproduce each family. The set cannot estimate the general difficulty or solvable fraction of finite transformation tasks.

Run in the task directory with `JUDGE` set to the actual path of `tests/experience43/judge.py`. The generator reads no existing tasks, answers or models. The evaluator runs separately. `READY` contains SHA-256 digests for four files.

```sh
python3 -B make.py | cmp - cases.txt
python3 -B "$JUDGE" cases.txt | cmp - answers.txt
shasum -a 256 -c READY
```
