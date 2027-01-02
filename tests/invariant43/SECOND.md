# Second evaluation protocol

In the first evaluation `g4` solved 63 of 76 original tasks, down from 67. The first set, the counterexample to the always-true condition on the original lessons and the outcomes on two additional earlier tasks are known. Exclude them from second-round evidence on new tasks.

Training still exposes only the original 100 lessons. The executor, candidate grammar and two read budgets remain fixed. Only question selection and scoring change. First use the initial `g4` to select the threshold to challenge. The program tries to construct extra obligations that change the threshold decision. Report success only after independently checking equality of accepted words. Challenge the trained `r3` once more as a development diagnostic excluded from selection. Its result cannot update the learner.

Measure the actual cost of each method on four representations of each task. Compare each branch against the cheapest single strategy learned from the original lessons alone. A method switch carries no penalty of its own. For each representation remove the largest positive contribution from any one task, then take the smallest of the four remaining gains. Maximize the sum of these conservative gains for the two branches. The learner may fall back to a fixed strategy. Candidate split points come from the original lessons and must leave at least eight original tasks on each side.

All four versions share the same measurement records. Only the evidence available for selection changes.

- `r0` uses originals only.
- `r1` uses the first three representations.
- `r2` uses all four and retains the largest contribution.
- `r3` uses the full procedure and is the designated primary method.

Evaluation uses only `finalA`, `finalB` and `finalC`, prepared independently by three internal authors around the start of the second experiment. They knew the project context. This is an internal check. Score both versions of each task separately. The primary metric is exact answers on original tasks at 50,000 reads. Also report paired successes, the effect of fixing the old choice versus allowing a new choice on the same rewrite, total reads and results at 2,000,000 reads. Include `g4`, old strategy 124, low-cost fixed strategy 167 and all ablations. The original independent evaluator checks all tasks. Distinguish proof timeouts from a failure to find a word. The version and primary method remain fixed after evaluation.
