# Can Goodboy solve problem 101 faster after 100 lessons?

**It needed far fewer attempts on problem 101. On other problems, experience could hurt.** The [first offline experiment](#why-the-first-method-failed) exposed a counterexample. In the second, a frozen Goodboy executable accumulated experience. We then compared fresh processes of the same binary with and without that experience.

Run this from the project root with Goodboy, the system C toolchain and POSIX utilities. No Python, network or model service is needed.

```sh
make -s -j1 kit
sh tests/experience43/offline.sh
```

The [script](../../tests/experience43/offline.sh) starts from the [100 numeric tables](../../tests/experience43/course.txt). After the training process exits, a single number passes to a new process. Both conditions solve [set C](../../tests/experience43/exam-c.txt) and [set D](../../tests/experience43/exam-d.txt) before the script checks the judge's results. Use the [independent judge](../../tests/experience43/judge.py) to recompute optimal answers for new inputs.

## What happened on problem 101

A relay panel must apply **the same sequence of buttons** to every specified startup state and reach each requested destination. Find the shortest sequence, breaking ties lexicographically. The solver sees anonymous IDs, each button's effect on every state, and the required endpoints. It never sees physical names, the author's original sequence or the shortest answer.

The program starts with the empty sequence. It finds a start that disproves the current guess and requires the next candidate to satisfy that start. It adds counterexamples until a candidate works on every required start. Each search tries shorter sequences first. Every valid solution must satisfy the selected subset. If that subset's shortest solution passes full verification, it is also shortest for the whole problem. Exhausting the subset without a solution proves impossibility. Exhausting resources yields an unknown result.

| Same problem and binary | Counterexample starts in order | Candidate programs after the empty sequence | Expansion attempts | Table reads |
|---|---|---|---:|---:|
| No experience | 0, 1, 6, 10 | b → df → bcbdf → cbcdf | 1,586 | 5,919 |
| 100 lessons | 9, 1, 15 | c → cbdf → cbcdf | 489 | 1,575 |

Both found `cbcdf`. The trained process first checked start 9. Its target was 5, but five buttons left it unchanged. Button c passed that test and left start 1 unchanged, although 1 needed to reach 11. The next candidate, cbdf, met both constraints but sent start 15 to 1 instead of leaving it in place. Adding this third counterexample yielded the final program. The judge [reconstructed the trace](questions/audit.txt) by solving each subset independently. The actual binary supplied the expansion and read counts.

### What it learned

Researchers supplied four observations. The solver could count how often a target occurs, how many transitions enter the target, how many distinct states are reachable from a start in one step and how many actions leave that start unchanged. It could select their direction and priority. On each lesson it first solved using prior experience, then compared the costs of 57 priority orders. It tracked separate scores for uniform and nonuniform target multiplicities. The lessons share a mathematical domain.

Both conditions eventually chose the same order. **Start where many actions have no effect. Break ties in favor of starts that can reach more distinct states.** This choice has code 68. Packing the two records in base 81 gives [5576](questions/memory.txt). Removing it restores input order. The number alone solves no task.

The program selected and combined existing observations. The researchers wrote the four observations, composition rules, search, scoring and verification. The experiment provides no evidence of unrestricted invention of observations. The roughly 91 KB executable remained present throughout. Four digits describe only the learned choice. [Selection and learning](../../tools/experience43/questions/ask.boy) · [Evidence-driven search](../../tools/experience43/questions/queue.boy) · [Per-lesson updates](questions/course.tsv)

## Same program with and without experience

The [plan](questions/plan.md) and [freeze hashes](questions/FROZEN.sha256) were saved before reading the new tasks. Three independent authors prepared the [100 lessons](../../tests/experience43/course_independent/NOTES.md), [relays and alarm recorders](../../tests/experience43/unseen_c/NOTES.md), and [database cleaning and event listeners](../../tests/experience43/unseen_d/NOTES.md). External models participated in development and task creation. Authors shared project context but had separate roles. They wrote and sealed the tasks before the solver freeze. The main team opened them afterward. **This was an internal pilot with separate authors. A domain-free evaluation by outside third parties remains open.** Every task used finite deterministic transformations.

Training and formal evaluation ran locally. Goodboy code handled solving and learning. A Python standard-library judge enumerated the full mappings over all starting states and replayed the result symbol by symbol. Both conditions could revise guesses within a problem. Each test started from the same memory snapshot for its group and wrote back no test feedback. Both had identical inputs, depth 16, at most 60,000 distinct mappings per search and the same cumulative per-task table-read budget. Feature extraction, search, retries and verification all incurred charges. CPU time is reported separately because reads omit some work.

| 50,000 reads per task | C, 32 tasks | D, 26 tasks | Total | Gained / lost vs fresh |
|---|---:|---:|---:|---:|
| 0 lessons | 27 | 20 | 47 | — |
| 10 lessons | 30 | 22 | 52 | 7 / 2 |
| 50 lessons | 31 | 20 | 51 | 4 / 0 |
| 100 lessons | 31 | 20 | 51 | 4 / 0 |

Results include correct impossibility proofs. Every miss was an unknown due to a limit. No incorrect program was submitted. The 100-lesson gains all came from relay tasks 3, 9, 11 and 13. On task 3 the trained process found `adbdbfa` in 15,205 reads. The fresh process could not afford its next probe after 49,999. **Ten lessons solved more tasks here. A hundred lessons did not consistently beat ten.** The order at lessons 50 and 100 was identical, with changes in between.

At 2,000,000 reads per problem both scored 58/58. Reads fell from 1,426,433 to 1,412,310, roughly 1%. Reads decreased on 20 tasks and increased on 38. Only the relay group improved in aggregate. Task 5 rose from 101,506 to 166,921. The median of five full-batch timings changed from 3.503 to 3.529 ms on C and 4.368 to 4.321 ms on D. There is no evidence of consistent batch speedup. Training cost an additional 49.37 ms and 19,545,318 reads. Compilation took 163.23 ms and the binary was 91,072 bytes.

[Full results and timings](questions/results.txt) · [C by task](questions/unseen_c.csv) · [D by task](questions/unseen_d.csv)

### Deletion, substitution and renumbering

These diagnostics followed formal scoring and did not change the learner.

- Removing all experience yielded 47 correct. Keeping only the first criterion gave 50, only the second 47, both 51, and reversing them 49. Of 57 fixed orders shared across groups, 6 reached 52. None of these post hoc winners went back into the program. [Ablation](questions/ablation.csv)
- Each problem received 16 reversible state renumberings, preserving operation order, targets and answers. Over 928 repeats, correctness rose from 798 to 837, with 50 gains and 11 losses. All net gains remained in the relay group. Net gains per batch ranged from 0 to 4. **These are repeats of 58 problems, not 928 new problems.** [Renumbering log](questions/renamed.txt) · [Individual data](questions/renamed.csv)

## Why the first method failed

The first experiment extracted anonymous equations from coincident paths in 100 development worlds. Button names became variables. In a new world, each binding had to hold for every symbol before the solver could skip a longer or lexicographically later path. For example, it tested XX = X and XX = the empty operation separately. Agreement at a few starting states cannot establish a global rule.

On the [development set](screen.txt), storing equations reduced reads from 1,924,883 to 1,701,269. Recording collisions during each new search used only 1,592,869 and avoided up-front verification. The program then learned an order for adding starts in batches. It chose representatives of different outcomes first, then probes with 3, 4 and 7 starts. On the course, 98/100 had full answers within budget. The other two cast no ordering votes. [Learning record](lessons.tsv) · [First implementation](../../tools/experience43/evidence.boy)

Every method correctly judged all 68 problems from [author A](../../tests/experience43/unseen_a/NOTES.md) and [author B](../../tests/experience43/unseen_b/NOTES.md). The main method read 3,178,258 cells versus 5,379,976 for within-task collision recording. A fresh solver starting with one requirement and adding one counterexample at a time in input order needed only 1,958,819. The original method spent roughly 62% more. Each search had the same capacity and retries accumulated, but the first experiment imposed no common hard per-task budget. The second kept this strong baseline and learned which counterexample to examine first. [First protocol](protocol.md) · [Rotating timings and search volume](trials.txt)

## Full replay

Run from the repository root or the unpacked research bundle. The first two commands check each round's frozen files. The evaluations regenerate results in their respective directories. Timing depends on the machine. The solver has no access to task-generator source or judge answers.

```sh
shasum -a 256 -c evidence/experience43/FROZEN.sha256
shasum -a 256 -c evidence/experience43/questions/FROZEN.sha256
make -s -j1 kit
sh tests/experience43/offline.sh
python3 -B tests/experience43/measure.py --sealed
python3 -B tests/experience43/questions.py
python3 -B tests/experience43/audit.py
python3 -B tests/experience43/rename.py
```
