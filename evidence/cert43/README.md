# What should the 24th measurement be?

[Standalone Goodboy example](../../examples/instrument.boy) · [Raw comparison](final/scores.csv) · [Gains and losses](diagnostics.txt) · [Replay script](../../tests/cert43/replay.sh)

An earlier judge knew the real instrument and checked each submitted answer on all 256 settings. The program saw only 24 readings. Could it rule out every other explanation? That distinction matters when a program must decide on its own whether to stop or keep asking.

## Replay one instrument

The first 23 readings of [instrument 7](final/example.json) fit two worlds. One depends only on bits 2, 5 and 7, counting from zero. The other also depends on bit 4. The program chose setting 164 for measurement 24. The two worlds predicted 3 and 0. The instrument returned 3, leaving only one function in the allowed family.

```sh
make -s -j1 kit
build/goodboy release build/instrument examples/instrument.boy
printf '%s\n' '?' 2 2 1 2 1 1 2 1 3 0 3 3 0 0 3 0 0 2 3 1 1 0 2 3 | build/instrument
```

This command replays the original readings. With a real instrument, enter a question mark first. The program outputs one setting at a time and waits for its reading. The final line is `= 165 2233001100112233`. Index the 16 cells by submasks of 165 in ascending order to predict every setting. The mask may include irrelevant bits. The program prints `= ?` for insufficient evidence and `= !` when the readings exclude the entire family. See the [protocol](../../LANGUAGE.md).

**Assumptions.** Eight binary switches, deterministic noiseless readings from 0 to 3 and at most four influential switches. The program considers all 70 sets of four switches. Smaller dependencies can be padded. A conflicting reading for the same local setting eliminates a table. Any compatible table with an empty cell admits two distinct legal functions by filling that cell differently. Once all remaining tables are complete, they must agree on all 256 entries to prove uniqueness. An [independent judge](../../tests/cert43/rule.py) constructs counterexamples and checks the full function. This certificate is conditional. In the five-switch stress test the selected first-round policy detected contradictions on 21 of 24 devices. On the other 3 the false premise led to wrong conclusions. [Out-of-domain data](stress.csv)

## First revision — audit correct answers

In the [previous round](../culture43/README.md), observing six fragments of behavior yielded 381 correct answers, while starting fresh yielded 376. Excluding 144 out-of-domain challenges per condition left 720 in-domain attempts. Only 5 and 7 answers respectively were uniquely provable. With full observations, 18 of 429 correct answers were provable. With the stronger program-transfer approach, 153 of 591 were provable. The old correctness counts still stand under full-domain verification. The new metric asks whether the observations also supported other answers. The [audit](preaudit/audit.csv) includes [two devices](preaudit/twins.json) that agreed on all 24 measurements but returned 3 and 0 with every switch off.

Take two disjoint sets of four switches. Each side has 16 local settings. Each measurement connects one setting on each side. A fixed design that rules out ambiguity for every possible pair of functions must connect this graph. Otherwise, assign different values to different components. Looking up the left and right endpoints separately then agrees on every measured edge and disagrees across components. Connecting 32 vertices needs at least 31 edges. Every fixed set of 24 measurements has a blind spot. This lower bound leaves open whether an adaptive policy could handle every device.

The native policy looks for disagreement among surviving tables and opportunities to fill empty cells. It assigns a heuristic weight of 2^h to a table with h holes. Voting estimates the weight eliminated under the least favorable known reply and credits an unknown cell at three quarters. Real measurements eliminate hypotheses. Weights play no role in the proof.

- On the old development set, a fixed schedule certified 31/120. Weighted disagreement reached 104/120. All 16 misses depended on two switches. Greedy choices could leave too few measurements to finish. [First comparison](pilot.csv)
- The next policy asked whether a partial plan could still be completed. For a tentative two-switch explanation it allocated six measurements to each of the four value pairs. Within each group the other six columns each contain three ones. If no two are identical or complementary, any pair covers all four values. Columns with identical prefixes need enough distinct suffixes. The program checked this with binomial coefficients. This preference orders queries without eliminating other functions. [Second run](pilot2.csv) reached 120/120.
- Feeding each single switch directly to the output defeated the policy on all eight cases. A [12-row design generated offline](../../tests/cert43/design.py) covers all eight combinations of every triple and gives each switch a distinct four-row prefix. While a single-switch hypothesis survives, the program tries flipping that column and measuring again. This certified 8/8 single-switch cases and retained 120/120 on the old set. Flipping too early hurt two-switch performance. [Development trace](stress.csv)

## Second revision — independent tasks and swapped queries

[Plan](plan.md) · [Problem specification](prompts.md) · [Experimental groups](sessions.tsv) · [Task structure](AC/README.md) · [Per-device traces](final/routes.csv)

Policies AA and AB faced an independently generated set AC. Separate directories on one host provided procedural isolation only. The Goodboy policy was frozen before AC was opened. Evaluation used local programs only. The other solvers issued queries through pipes and reproduced their behavior exactly when the test order was reversed. The 144 full functions were deduplicated against earlier mainline tasks and had no exact overlap with the 6,431 distinct development functions recoverable from AA and AB's logs.

| Same 144 instruments, at most 24 measurements each | Uniquely certified | Total measurements | Process CPU ms |
|---|---:|---:|---:|
| Previous fixed schedule | 53 | 3,456 | 13.6 |
| Fill compatible tables only | 51 | 3,456 | 68.8 |
| Add disagreement | 127 | 3,456 | 63.6 |
| Also weight by holes remaining | 138 | 3,456 | 70.1 |
| Protect future feasibility | 144 | 3,456 | 74.6 |
| Preselected full policy 7 | 144 | 3,456 | 56.7 |
| Shift policy 7's queries to the next device | 8 | 3,456 | 14.4 |
| [AA](AA/REPORT.md) | 144 | 3,149 | 284.5 |
| [AB](AB/REPORT.md) | 144 | 3,118 | 175.9 |

The shifted control reused another device's settings with the current device's readings. Its timing excludes schedule precomputation. Policy 7 always took 24 measurements in this trial. AA and AB used Python and could stop early. The native program also certified and emitted its result. These local process timings include startup and exclude the external judge. See [wall times](final/cost.csv). The new tasks had no single-switch devices, so the single-switch rule alone contributed no additional solves.

## Third revision — expose differences with rare exceptions

All three policies reached full marks, prompting a [new stress test](challenge.md). Select four switches and designate one as primary. The instrument normally returns that switch's value, except for one of the 16 local settings where it returns 2. The researchers enumerated all 70 × 4 × 16 cases. The solvers had no access to the generator.

The two independent initial fixed designs used the same settings in different orders. They covered every four-bit projection and certified 98/144 on the earlier test, up from 53/144. On the 4,480 new devices they always observed the exception and **never ruled out the other explanations**. The native policy certified 3,645 devices, AA certified 3,294 and AB certified 3,719. [First exception and outcome](rare/summary.csv) · [Prefix analysis](rare/cutoffs.csv) · [Cost](rare/cost.csv)

When the native policy first saw the exception at query 13, it certified 139/139. At query 18 it certified 25/123. It failed every time the first exception came at queries 21–24. The revision kept the interruptible opening and then prioritized disagreement among the bitwise complements of the 12 rows. It stops as soon as the full proof succeeds. Forcing all 12 opening measurements reduced the result to 3,545 and was discarded. [Revision tool](../../tests/cert43/refine.py) · [Second freeze](second.md)

| 4,480 devices per group | Original 7 | Revision 8 | Gained / lost | Total queries |
|---|---:|---:|---:|---:|
| Previously seen third reading | 3,645 | 3,744 | 384 / 285 | 104,252 → 104,180 |
| Exception hidden by flipping a normal reading after freeze | 3,537 | 3,642 | 389 / 284 | 105,461 → 105,359 |

In the second group the revision abstained 838 times with zero in-domain errors. Research-process CPU time rose from 1.326 to 1.466 seconds. Both groups share a latent structure, so this provides no evidence of cross-domain generalization. The final [standalone example](../../examples/instrument.boy) removes the research modes and Python controller and used 1.249 CPU seconds on the second group. Timings lack repeated paired estimates. [Development](refine/scores.csv) · [Confirmation](confirmation/scores.csv) · [Gains and losses](diagnostics.txt) · [Timings](confirmation/cost.csv) · [Example timing](confirmation/product-time.csv)

## What runs without a model

Researchers designed the question, controls, feasibility test and revisions. Goodboy independently selects each experiment from readings, forms and eliminates hypotheses, and emits a complete computational rule when evidence suffices. It still assumes eight switches, four output values and at most four influential switches. This study established neither autonomous selection of research questions nor a comparison with DreamCoder's network.

The [full replay](../../tests/cert43/replay.sh) rebuilds three designs and the final executable. It replays old tasks, independent tasks and both rare-exception groups, comparing each query, decision and independent judgment. Only timings are excluded. The final example matched the frozen revision step by step on [9,266 trials](confirmation/verified.csv). [Log](replay.log)

```sh
nice -n 15 sh tests/cert43/replay.sh "$(mktemp -d)/cert"
```
