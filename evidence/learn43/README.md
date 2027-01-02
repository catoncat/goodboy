# Goodboy after 100 tasks

**Transfer depended on the test.** Across four sets withheld from ranker selection, 100 exercises changed the number of solves by −1, +2, +7 and +2. The prespecified primary test failed. Remembering provably redundant operations reduced search but added no solves by itself at the original 16,000-action limit. A separate experiment synthesized reverse queries from numerical observations. It achieved larger gains with a more elaborate receiver.

[Original plan](plan.md) · [Selection](choice.md) · [Replication protocol](decision.md) · [Independent authors](independent.md) · [Study design](sessions.tsv) · [Task specifications](prompts.md) · [Offline replay](../../tests/learn43/replay.sh)

## Information available during development and testing

Strategies A–F shared the same interface. Five independently authored task collections (G, H, I, L and O) checked transfer. The study also compared receivers J and K and the behavioral conditions M and N. Materials were separated by directory and checked by digest on one machine with shared file permissions. The first proposals were frozen before selection-set feedback. Only local scripts and C programs scored the runs.

Each problem supplies 12 triples of (x, y, reading). Return one program or abstain. The grammar contains integers x, y, 0 and 1, addition, subtraction, multiplication, maximum, minimum and absolute value. Each task allows 16,000 search actions. Costs per action vary, so read the counts alongside timings. An independent evaluator checked all 3,249 points in [−28,28]². Full output vectors excluded duplicates of the course and previous sets. Existing development samples were also excluded. Tasks were taken in generator order. Deterministic families need not be independent random draws. Validation covers only the finite domain.

## What should be retained?

The [old library](../../tests/learn43/legacy.h) extracted callable functions from verified solutions. On the selection set it fell from 66 solves with no memory to 50 after learning, gaining 10 and losing 26. Learning only complete programs scored 49. Caching only complete programs scored 66. Bad priors consumed the next task's budget. See the [first attempts](field), [revisions](revised) and [per-task results](eval).

| Strategy | First pass, cold → learned | Revised, cold → learned | Set 2, cold → learned |
|---|---:|---:|---:|
|A|90 → 84|104 → 104|77 → 77|
|B|84 → 85|103 → 104|85 → 84|
|C|83 → 83|97 → 98|79 → 78|
|D|82 → 82|100 → 102|71 → 73|
|E|83 → 85|91 → 95|79 → 81|
|F|92 → 91|102 → 105|86 → 85|

[Revised F](revised/f/REPORT.md) replaced the library with saturating counts for 42 classes of short expressions in successful proofs. Its ranker reallocates the search budget. The 42 bytes measure only incremental experience. The rules, classifier and search code cost extra. F was selected before opening set 2. To isolate learning, compare each engine to its own cold start. Of 100 course tasks, 95 passed, 2 were wrong and 3 were skipped. The three training phases took 68.37 ms of process CPU in total.

| Test | Tasks | Passes after 0 / 10 / 50 / 100 tasks | Gained / lost | Errors, cold → learned | First task attempts |
|---|---:|---|---|---|---|
|[1 Selection](native/1/scores.csv)|120|102 / 102 / 104 / 105|3 / 0|1 → 1|15,020 → 6,446|
|[2 Primary](native/2/scores.csv)|120|86 / 86 / 83 / 85|1 / 2|7 → 7|5,603 → 5,846, both wrong|
|[3 Same author, new tasks](native/3/scores.csv)|92|72 / 72 / 74 / 74|2 / 0|3 → 2|6,078 → 6,199|
|[4 Author I](native/4/scores.csv)|120|80 / 80 / 80 / 87|9 / 2|3 → 3|14,802 → 9,081|
|[7 Author O](replication/scores.csv)|120|80 / 79 / 76 / 82|6 / 4|5 → 5|7,940 → 7,322|

Three course permutations all gave 86 → 85 on set 2. Changing only the observation seed gave 86 → 87 and 86 → 86. Three unrelated courses scored 69, 71 and 69 on set 4. Clearing counter 36 reduced 87 to 78 and pushed the first task from 9,081 attempts past the budget. Clearing everything still solved that task. Experience can interfere with itself. See [individual removals, shuffles and unrelated memories](audit/controls.csv). Task 107 went from unsolved to a [complete program](products/program-4-107-rank-100.boy) in 5,659 attempts.

The incorrect first answer on set 2 agreed on 3,248 points. At the origin it returned −1 instead of 0. The original observation scheme never samples the origin. All 7 incorrect programs had at least one counterexample inside the smaller square. Forcing two observations to the origin and a distant point led to abstention on the first task and dropped the cold score from 86 to 77. Automatically choosing (3,13) and (7,−2) from course counterexamples scored 82. Active sampling remains open. See [error locations](audit/ambiguity.csv) and [task results](native/2/detail.csv).

## Remembering which operations can be skipped

[merge](../../compiler/lessons.h) preserves search order. It checks up to 12 observed expression collisions per task point by point and skips equivalent steps only under the same prefix and ordering. Training confirmed 657 redundant actions, rejected 75 and saved counterexamples to suggest probes. An independent judge rechecked [all decisions](audit/verified-actions.csv). Author I's tasks were the prespecified replication. For budgets of 4,000, 8,000, 12,000 and 16,000, cold passes were 29, 69, 72 and 80. Learned passes were 30, 72, 72 and 80. Summing over all budgets increased the score from 837,332 to 885,293. At 16,000, actions fell from 1,050,039 to 1,001,421 while median batch CPU rose from 49.95 to 51.86 ms. See [reruns and cumulative curves](audit/budgets.csv).

Without new tasks, [reflect](../../compiler/reflect.h) found 808 potential duplicate pairs among 2,597 reachable expressions. Checking the first 640 in order confirmed 530 omissions. A revision used failures as probes to split false equivalence classes and find alternative predecessors. For example, (0,−28) separates `max(abs(x),1)` from `abs(x)`. With the same 640 full checks, it confirmed 627, rejected 13 and filtered out 138 early. Random order confirmed 502. The plan including the earlier 42 bytes totaled 957 bytes. The program discovered an omission plan within a researcher-supplied action language, collision hypothesis and verification procedure.

- On [reserved set 3](native/3/scores.csv), no rehearsal, random rehearsal and active rehearsal all solved 74. Actions were 622,136, 585,629 and 576,449. Active rehearsal cost 86.4 ms and lowered batch CPU from 37.0 to 35.6 ms. One batch could not cover this cost.
- Set 4 rose from 87 to 88 with either active or random rehearsal. Active rehearsal solved the first task in 8,454 attempts. Task 120 went from skipped to solved in 15,763. Removing the first 237 entries in discovery order gave exactly 16,000 attempts. Removing entry 238 exceeded the limit. This threshold was identified after the run. See [withdrawals](audit/withdraw.csv) and the [compiled solution](products/program-4-120-active.boy). Removing the whole table restored the original behavior task by task on sets 2–4.
- See [training and generation costs](native/memory/training-cost.csv), [negative results](development) and [compiled program digests](products/verified.csv). Five main conditions on sets 1–4 yielded 1,735 successful observations representing 424 distinct programs. All were compiled and checked over the full square. Only examples are archived. Use `full` to regenerate them all.

## The last message

### Does sending choices directly help?

The interface cannot export internal model representations. We tested whether a receiver could construct a ranking program from choices alone. Independent sessions M and N saw the same [32 anonymized pairs](signal/choices.txt), each with 12 rows and randomized sides. M sent [32 decisions](signal/direct.txt). N saved a [written rule](signal/rule.txt) before sending [decisions](signal/language.txt). They differed on 4 bits in a single trial each. The receiver never read the prose. On a case-insensitive macOS filesystem the start marker collided with the existing signal directory, so it cannot establish start order. Both messages and the receiver were frozen before author L started.

The [receiver](../../tests/learn43/signal.c) chose among 13,104 small ranking programs to match the votes. Each 4-byte message also required 5,103 bytes of development observations, 3,795 bytes of receiver source, the shared searcher and 42 bytes of experience. The direct program `0 3 4 0 3 1` adds to each intermediate u half the number of rows satisfying u + target ≤ 0, truncated to an integer. The written-rule group produced `2 0 3 1 1 0`. The scoring space and solver were identical.

| Test | Empty | Random / shuffled | Direct | Rule first |
|---|---:|---:|---:|---:|
|L first 60|44|44 / 44|44|44|
|L second 60|34|34 / 34|34|33|
|O new author, 120|82|82 / 82|82|83|

On task 132, the direct message reduced 15,379 attempts to 2,790. Flipping bit 3 alone yielded 15,334. See the [bit trace](followup/signal-132.csv). Total attempts on L were 1,031,781 with direct choices and 1,046,207 with no message. Cold fitting canceled the savings. The winner reversed between tests. This shows neither a consistent advantage nor whether the model processed language internally. [Bit controls](channel-eval/flip.csv) · [Original measurements](channel-eval/scores.csv)

### Sending only observations

[J](messages/j/REPORT.md) sent six point clouds totaling 1,152 bytes for a receiver to reconstruct operational relations. Development gains reversed on L's two sets, from 44 and 34 to 41 and 31. [K](messages/k/REPORT.md) sent 39 cards of 32 input/output triples each, 3,744 bytes with no task answers. The receiver tried both directions, synthesized forward and inverse expressions covering the observations from 2,860 base candidates and searched for intermediates consistent with multiple readings. It obtained 35 plans. Both replaced the underlying searcher and ignored F's 42 bytes. Compare each to its own empty-message control.

| Test | Trained F | K empty | K full | K reduced |
|---|---:|---:|---:|---:|
|[L first 120](channel-eval/scores.csv)|78|81|89|90, post hoc|
|[L remaining 72](followup/scores.csv)|48|49|52|52|
|[O independent 120](replication/scores.csv)|82|87|93|90|

Both initial L sets gained 4 net solves. Removing just card 3 of 39 erased all 8 gains, restoring 81. [Individual withdrawals](followup/perturb.csv) show redundant plans can hurt. Task 126 asked for x(x²−y²)+|y|. The machine tried subtracting |y| and dividing by x, handling zero rows separately. It matched (x−y)(x+y) among existing columns, reconstructed the answer by multiplying and adding, and verified all inputs independently. The cards did not supply this combination. [Generated code](followup/answer-5-126-full.boy) · [Trace](channel-eval/L1-k-bytes.trace)

All 8 gains combined reverse addition or subtraction with multiplication. **Researchers chose the first three cards on that evidence.** The [reducer](../../tests/learn43/shrink.py) then removed observations while preserving four derivations and their wildcard conditions. Five observations and three length bytes formed this [18-byte message](shrink/small.bin), shown as signed bytes.

```text
1    4  3  7
1   -2  4 -6
3   -2 -3  6    0 -2  0    0  2  0
```

The receiver cycles each card to 32 rows. Repetitions add no information. It supplies the operations, enumeration order, inverse language, wildcards and index. The short samples do not uniquely identify the operations. K's source costs 11,327 bytes, the interface 1,883 and shared headers 13,674 and 6,492. The local executable is 69,488 bytes. These results establish no minimum encoding, novel mathematical algorithm or transfer of internal activations.

On L's remaining 72 tasks, 12 equal-length random messages and 12 shuffles all scored 49. Batch CPU was 29.04 ms reduced, 52.22 full and 25.60 empty. Raising the empty budget to 48,000 still solved 49. At the 50 ms cutoff on the initial combined L sets, the full message solved 54 and the reduced one 90. Process time was read after each task and included initialization. Three repeats measured timing noise only. [Timing records](followup/timing.csv)

On O's 120 new tasks, empty scored 87 correct and 5 wrong. Reduced scored 90 and 4, gaining 5 and losing 2. Full scored 93 and 4, gaining 6 and losing none. Median batch CPU was 42.65, 47.66 and 68.06 ms respectively. All 12 equal-length random controls scored 87. Shuffles scored 85–87. Both tests have limited effective controls. The shortest message lost some capability. These gains are separate from the 100-task study and cannot be added together. No direct neural DreamCoder comparison ran on these tasks.

## Local replay

Run from the research checkout root. The source kit includes native learning commands. The research bundle adds optional searchers, frozen materials and validators. Compilation, execution, generation and verification of the searcher work offline without Python. Batch experiments use the Python 3 standard library and a C11 compiler.

```sh
make -s -j1 cards
work=$(mktemp -d)
GOODBOY_SEARCH="$PWD/build/goodboy-cards" build/goodboy derive "$work/energy.boy" 28 1 tests/learn43/energy.boy
printf '4\n3\n' | build/goodboy run "$work/energy.boy"
nice -n 15 sh tests/learn43/replay.sh "$(mktemp -d)"
```

The energy example reuses opened L task 126 for integration. Expected output is 31. Here `derive` selects its own observations and completes search in 13,357 attempts. The independent check covers 3,249 points, and the generated program rejects inputs outside that domain. Of [12 observations across two existing applications](integration/status.csv), 8 passed and 4 yielded no program. Delivery observation 4 failed on (−1,0) and failed again on retry. Default compilation and search remain unchanged.

Supply `full` as the second script argument to rerun all 37 conditions and recompile the 424 distinct answers. The caller's directory is retained for review. Timings and executable sizes describe this machine. Replaying the archived inputs is a regression check. See the [language reference](../../LANGUAGE.md) and [unfamiliar worlds](../outer43/README.md).
