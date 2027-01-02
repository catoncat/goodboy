# Learning in unfamiliar worlds

A world has states represented by 6-tuples of integers from 0 through 6. Five unknown actions numbered 0 through 4 each map every state to another valid state. The transitions are deterministic and fixed within a world. Learning starts from scratch for each world. The only observation interface is `probe(state,action)`, which permits any valid input. The rules, world identifier and generator remain hidden. The program must not inspect the callback or the evaluator. Independently designed worlds need not share any particular structure with the public examples.

## Interface

`agent.py` is a self-contained Python 3 standard library module. It must import without executing the experiment or producing side effects. Learning and solving use no external files, timing dependencies, neural networks, gradients or services.

- `discover(probe, limit) -> memory` sees no goal. It may make up to 256 calls to form and challenge hypotheses. Memory must be serializable with `pickle`, at most 128 KiB and usable after a process restart. `explain(memory)` returns up to 3000 characters documenting a reproducible probe, failure or discovery and its use.
- `solve(memory, probe, start, goal, limit) -> list[int]` may also return `None`. Each task starts independently from the snapshot without writing back. Each call counts toward `limit`, including repeats. Return at most 16 actions taking the start to the goal. The evaluator independently replays each step.

Each world has 24 tasks with random starts. The goal is obtained by applying 5 to 10 random actions from the start. The generating route is hidden. Any valid route within the limit is sufficient. Each task allows 384 calls. The `memory=None` control allows 395 calls per task and uses the same solver with discovery removed. It may learn again within the task. The empty-state baseline must retain the solver's full capabilities.

Special cases keyed to world names, task numbers, seeds or specific input values, hardcoded development answers and attempts to infer the generator's random sequence are excluded.

## Resource limits and controls

Development targets are about 0.4 CPU seconds per world for learning and 0.04 CPU seconds per task on average, including local simulation and computation. Evaluation allows about 2 CPU seconds per world per condition, including startup, discovery and solving. An overrun may abort the run. All randomness must be reproducible.

`practice.py` supplies ordinary queue search as a public baseline. Development can use public environments and independent counterexamples. The solution must be independent of the practice implementation, modules and generator interface. During evaluation an isolated worker sends queries to the evaluator. The test harness owns the input and output channels, so `agent.py` must not print.
