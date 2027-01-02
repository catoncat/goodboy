# Metering water with two tanks

Two opaque tanks hold an uncertain integer volume. Public arguments give A capacity, B capacity, initial total lower bound, delivery target and deadline. A lower bound of 8 allows 8, 9 or 10 total. Guarantee empty A and exact target in B simultaneously at shutdown for every legal split. Overflow protection, idling and full tanks give no feedback.

| ID | Command | Effect | Ticks |
|---|---|---|---:|
| 0 | balance | Compare A with B | 1 |
| 1 | weigh | Compare total with target | 1 |
| 2 | feed | Add two to A up to capacity | 2 |
| 3 | drain | Remove two from B down to zero | 2 |
| 4 | deliver | Pour A into B until A empty or B full | 1 |
| 5 | return | Pour B into A until B empty or A full | 1 |

Only the first two return `below`, `equal` or `above`. Actions may repeat. Minimize worst readings, reconsider after each reply, break ties by lowest ID and stop immediately on universal success.

## Capacity counterexample

All nine starts of `4 7 8 1 16` admit one sequence. Fill B from A, feed A twice to fill it, drain B three times, transfer A's four units and drain B twice. Exactly one unit remains after sixteen ticks.

With B reduced to six this sequence leaves zero. Even unlimited time cannot guarantee one unit because start (2,6) and even capacities preserve even quantities under feeds, drains and boundary pours. Readings cannot overcome parity. Target two restores feasibility.

## Sampling and checks

The 24 rows of `cases.tsv` sample deadline boundaries for reading limits and the capacity change. Minimum guaranteed times follow.

| A | B | Lower bound | Target | 0 | ≤1 | ≤2 | Unlimited |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 7 | 8 | 1 | 16 | 15 | 13 | 13 |
| 4 | 6 | 8 | 1 | Impossible | Impossible | Impossible | Impossible |
| 4 | 6 | 8 | 2 | 10 | 10 | 10 | 10 |
| 4 | 7 | 8 | 2 | 10 | 10 | 10 | 10 |
| 3 | 5 | 2 | 4 | 11 | 11 | 10 | 10 |
| 3 | 5 | 2 | 3 | 6 | 5 | 5 | 5 |
| 5 | 8 | 2 | 6 | 13 | 13 | 12 | 12 |

The oracle simulates unit flows and enumerates reachable volume sets without including time in nodes. For each reading limit assign zero to goals and use the preceding layer's worst reply plus reading cost for observations. Reverse shortest paths include arbitrary silent actions. Identical successive time vectors imply convergence. Restore local minimum readings for remaining time then try IDs in order.

From the project root add a memory path for `controller --memory` plus five sampled `plan --memory` checks. Use `--plans` to generate and compile separately for every case. Infeasible cases must leave no file.

```sh
nice -n 16 python3 -B tests/refine43/held/blind3/judge.py build/goodboy
nice -n 16 python3 -B tests/refine43/held/blind3/judge.py build/goodboy evidence/refine43/study/rebuild.mem
nice -n 16 python3 -B tests/refine43/held/blind3/judge.py build/goodboy evidence/refine43/study/rebuild.mem --plans
```

The baseline had six refusals with exit 3 and 18 feasible inputs, 12 silent, two requiring one reading and four requiring two. All 178 paths matched and 20 interruptions or wrong replies exited 2 in place. The cases share a mechanism.

Both frozen `rebuild.mem` entry points passed 24 cases, 178 traces and 20 invalid inputs each. Standalone products received only requested readings without the problem, start or memory. [Record](../../../../evidence/refine43/held/blind3.log)
