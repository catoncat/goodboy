# Discovering structure in unfamiliar worlds

This small experiment synthesizes action sequences in finite, deterministic, fully observable worlds that permit arbitrary queries. A state has six coordinates of seven values each. There are five anonymous actions. The learner receives no formulas, names, reward function, world ID, demonstrations or expected structure.

Four independent approaches used a common public interface and four development examples, with freedom to revise their mechanisms. Authors S and U each designed three new worlds independently. Freeze the source and evaluation plans separately and compare every method. Separate workspaces and responsibilities on one physical computer provide procedural separation only.

## Tasks and evaluation

Generate 24 tasks per world from seed 79170613 plus 8123 times the world index. Draw six independent integers from 0 through 6, then apply 5 + (task index mod 6) random actions. Both indices start at zero. Any correct sequence of at most 16 actions qualifies. Keep easy cases and those whose start equals the goal. The independent evaluator supplies only the start and goal and replays each step.

Discovery receives only probe results, with no evaluation tasks and at most 256 probes. Freeze the experience as at most 128 KiB of local data. A new process restores a copy for each task and permits up to 384 queries over the same actions. Without experience allow 395 per task, totaling 9480, slightly more than 9472 with discovery. Also run ordinary breadth-first search under an equal budget. For the mismatched control, transplant the previous world's memory cyclically in the order S0, S1, S2, U0, U1, U2.

Report totals and per-world results for each method, including errors, abstentions, queries, snapshots and process CPU. Allow 2 CPU seconds for discovery and solving combined, counting only completed submissions at timeout. Independent judging and pipe waits are excluded from learner CPU. Report wall time separately. Test tasks cannot feed back into learning.

Compare each method before and after learning and examine any structure recovered from behavior. Retrospectively selected combinations receive no score. State any restrictions imposed by a fixed hypothesis family. The experiment is separate from the compiler's two-input integer tasks. It tests hypothesis generation in these new worlds only and cannot establish general ability in open environments.
