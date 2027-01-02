# Checking every search decision

From the repository root use the local toolchain and Python 3 standard library. Temporary outputs are removed automatically.

```sh
make -s -j1 kit
python3 -B tests/practice43/replay/check.py
```

With seed 20270102, `check.py` generates 980 small transition tables covering hidden durations, identical successors, losing and recovering a goal, actions that ask in some states and remain silent in others, and observations with constant replies. Python retains all histories with their budgets and caches only identical history lists. It enumerates legal actions and all observable replies, minimizing the worst question count at each node and breaking ties by lowest action ID. It uses no cross-deadline reuse, policy ordering or single-state lower bound.

`trace.boy` solves each table with 25 candidate searches and the original. Only after fixing a policy does it replay every true start. It checks local optima, action IDs, legality, deadlines and final states at each step. Replies advance the solved policy. This tests internal decisions, without benchmarking emitted code or standalone executables.

Expect 350 tables with no guarantee and 630 with worst-case question counts of 0 through 5 distributed as 328, 178, 95, 22, 6 and 1. Each search replays 1,421 feasible starts in 3,436 steps. Additional checks cover 64 questions, distinguishing infeasibility from exhaustion, exactly 4,096 states, the 8,192-lesson limit, wraparound and out-of-range inputs. These cases contribute only to correctness checks.
