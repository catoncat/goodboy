# Frozen protocol for cross-task learning, self-generated practice and guidance

Freeze all three experiments before lesson 1. The learner receives 12 input/output examples and submits a candidate or abstains. The independent evaluator checks all 128 points. Course families and formulas are development material. An independent author supplies the test generator. Before training, only its file digest and interface are visible. Generate the test tasks after training and return no test feedback. Five independent development experiments received the same practice set.

## 1. Composition across tasks

Start lessons 1–100 with empty memory. Evaluate tasks 101–116 using read-only snapshots at 0, 10, 50 and 100 lessons. Compare blank memory, whole-task replay, composable whole tasks, shared fragments without eviction, a capacity-limited fragment library and removal of reverse lookup. Three memory representations use the same verified solutions, differing only in retention and use.

Allow 16000 attempts per task. Generation, lookup and scoring each count once despite different costs, so measure process CPU independently. Recombination is the first target. Causal deletion experiments are retrospective diagnostics only.

## 2. Self-generated practice

From the state after task 100, replay 64 old tasks or generate 64 new problems from the library. Generation runs separately and supplies only examples. Both conditions must solve the tasks again and pass independent verification. Also combine successful trajectories on generated tasks into new ranking programs.

Evaluate tasks 101–116 and 201–212. A control gives the original library 48000 attempts per task. This adds a maximum of 896000 attempts. Self-generated practice adds up to 1024000 attempts plus policy evolution. Report actual resource use because the computational budgets differ.

## 3. Search guidance

Fix the `grow` library after task 100 and the search engine. The primary strata are 16 recombination tasks and 12 tasks from other domains. Use `imagine` to generate 64 additional tasks from the library after task 100 with seed 924815 plus the one-based index. This group shares a generator with development data and is reported separately.

Except for the condition without additional ranking, each method selects the top 14 operands per operation from identical candidates in the same round after at least 4200 attempts. Compare original order, equality counts, squared cosine, frozen short code, and whole-expression log probability and mean per-symbol score from the official DreamCoder recognition network trained on this grammar. Every method has the same 16000-attempt limit. The network receives the same 12 points. Probabilities are confined to the comparison conditions. Record search-only CPU and network inference cost separately.

Freeze before opening every held-out set. Document reasons for tool corrections. Independent approaches can rewrite the whole algorithm. Report their batch CPU and evaluator outcomes separately from comparisons that change only the ranker.

## Evidence boundaries

The initial development heuristics and failures are in `guide/`. Development used 64 tasks generated from an independent ten-task pilot library with seed 12061 plus the index. Later tasks from that generator test only within-family transfer. Preserve task order for each round. A pass requires agreement at all 128 points. Agreement on this finite sample cannot establish equivalence for arbitrary inputs. Development scores remain separate from held-out scores.
