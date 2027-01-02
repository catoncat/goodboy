# Which hypotheses deserve trust when any switch may matter?

The [Goodboy application](../../examples/inquire.boy) probes a device with eight binary switches. Each setting has a fixed reading of 0, 1, 2 or 3. Anywhere from zero to eight switches may matter. The program chooses a measurement, proposes specific rules and records the first reading that refutes its previous prediction. It runs offline. This discovery strategy belongs to the application. Compiling another Goodboy program does not automatically give it the same ability.

**In the main held-out replication, 96 probes sufficed to predict the entire table for 135 of 192 devices.** Of 172 devices with five to eight relevant bits, 115 were exact. Choosing probes randomly and filling a minimum-support table without a dependency cap solved 31 overall. With all eight switches relevant, the application solved only 16 of 44. Refuting many bad hypotheses still leaves room for error.

## Two changes of mind

IDs use the zero-based [combined I, J and K order](final/exam.txt). These examples were selected after scoring. The program and scoring rules never used these IDs.

**Device 144.** At probe 24, every explanation needed at least five switches. The prediction was wrong in 200 cells. By probe 48 the lower bound had risen to six. Five joint flips filled the table with only 16 errors. Rule `26/2` predicted that XORing the input with 26 would XOR the reading with 2. Seven measured pairs supported it. Setting 90 read 3, so the program predicted 1 for setting 64. It chose 64 next and observed 2.

That counterexample at probe 49 invalidated the rule. By probe 96 the program proposed eight local substitutions partitioning the settings into twelve groups. Now all eight switches were provably necessary. The independent judge verified all 256 readings. [Three predictions and a counterexample](analysis/example.json) · [Transcript](analysis/transcript.txt)

**Device 70.** Switches 3, 5 and 6 explained all 96 readings. The program accepted this hypothesis at probes 48 and 96. At setting 213 it predicted 2, but the device read 3. The only error in the table appeared at probe 234 during exhaustive verification. After all settings, the minimum support rose from 3 to 8. [Failed hypothesis and check](analysis/miss.json)

### A conditional law

The first final substitution on device 113 was `0~34`. Changing switches 2 and 6 from both off to both on preserves the reading for any values of the other six bits. The program had seen only 12 complete pairs. The judge checked all 64 with zero errors. Removing the condition and flipping both bits unconditionally failed on 63 of 128 pairs.

An [additional audit](laws/clauses.csv) checked every reported joint flip and local substitution. Reports show at most five substitutions each. At probe 96 the main replication showed 310 substitutions. Of these, 211 held across their entire domain and 164 failed when relaxed to unconditional flips. Of 98 joint flips, 94 held everywhere. Counts include repeated occurrences and hypotheses the program declined to use. The audit accessed ground truth after execution. [Two cases](laws/two.json)

## What the program discovered

- Three hypothesis builders were supplied during development. Pairs of unequal readings exclude inconsistent switch subsets. An arbitrary pair of inputs suggests a joint flip with a fixed output change. Each new flip is also checked in combination with earlier flips.
- Global transformations miss conditional relations. For equal readings the program drops unchanged bits and retains two interchangeable local patterns. Support in at least two contexts lets it try the substitution in all contexts. If the substitution directly or indirectly merges settings with distinct measured readings, the whole substitution is discarded. New data can rebuild hypotheses.
- Early probes favor unseen changes. Later probes prioritize small tables that fit the remaining budget, disagreements and uncovered local conditions. The program compares full tables every four steps. It considers accepting a complete projection after at least 12 stable steps or another complete hypothesis after at least 24. Neighbor votes fill any remaining gaps. Even predictions withheld from use are scored.
- The design supplies dimensionality, four outputs, determinism, representations, priorities, thresholds and budgets. The program derives actual supports, flips, conditional substitutions, compositions, counterexamples and next probes from readings. It starts fresh on each device without cross-task memory.

## Two provable properties

1. `min` is the least number of switches forced by observations. A support must hit a differing position in every pair with unequal readings. Conversely, hitting all such differences makes a conflict-free local table possible, with arbitrary completion of unseen cells. The smallest such support gives the lower bound. It cannot decrease with more measurements and need not identify the actual switches.
2. `gap` is the minimum number of specified bits in an unseen pattern. `hide=m/p` gives a witness. XOR every reading satisfying `(x & m) == p` with 1 to obtain another table consistent with the observations. A nonzero difference depending on fewer bits could not hide because every assignment of those bits has been seen. This measures **the complexity of the difference**, not a probability of correctness.

A [separate judge](../../tests/open43/audit.py) checked the lower bound from unequal pairs, constructed a second table and validated the missing condition and first counterexample. It audited 1,440 predictions on 480 devices G–K. Reversing task order produced identical probes and reports. Exhaustive mode recovered all 480 tables and support counts exactly. [Individual checks](audit/checks.csv) · [Verification costs](audit/verify-cost.csv) Extra readings were excluded from prediction scores.

**A control constructed from a reported blind spot.** For a device returning its least significant bit, probe 96 reported `min=1 gap=6 hide=63/3`. The judge constructed a second device differing only at 3, 67, 131 and 195. Their first 96 probes and every report were identical. Exhaustive mode first chose the reported setting 3. One device read 1 and the other 0. An independent algorithm could already prove that the latter required six or more switches from 97 observations. After verification the program reported `break=97/3/1/0`. This deliberately constructed case did not contribute to independent test scores. [Readings and both tables](audit/twins.json)

## Evaluation rounds

Six independent implementations shared a neutral specification. The Goodboy implementation ran alongside them. Test authors supplied two initial sets and later three and two new sets. Thirteen independent development and authoring environments shared a machine and permissions. The evaluation ran heavy jobs serially. Only the main judge had ground truth. Interaction revealed requested readings only, resetting for every device. Python handled comparisons and audits. The deployed Goodboy application needs neither Python nor a model.

1. On [88 development devices](../../tests/open43/dev.py), single-switch invariance predicted 36 complete tables. Joint flips raised that to 48. Fixed probes dropped it to 33. All weighted and threshold cases failed, motivating conditional substitutions. Keeping the first probe policy reached 64. Probing only disagreements dropped to 58. [First development run](translate/summary.csv) · [Second](edits/summary.csv)
2. The [first](plan.md) and [second](second.md) versions were frozen before opening G and H. On 192 devices the first got 114 complete tables and prespecified mixed got 120. Disagreement-driven duel reached 133 but accepted 11 wrong tables. These sets then became development data. Combining small-table completion, disagreement checks and low-dimensional blind spots reached 143 with 115 accepted and none wrongly accepted. [First test](first/summary.csv) · [Second](second/summary.csv) · [Development ablations](control/summary.csv)
3. After [freezing version three](final.md), sets I and J supplied 192 standard tasks and K supplied 96 deliberately misleading stress cases. None of the 480 tables G–K duplicated another or any of the 88 development tables. Mathematical isomorphisms and private development sets of the six implementations were not exhaustively checked.

| Set | Probes | Exact tables | Unmeasured accuracy | Accepted correct / wrong | Previous prediction refuted | Of these, now exact |
|---|---:|---:|---:|---:|---:|---:|
| Standard 192 | 24 | 26 | 59.34% | 2 / 0 | — | — |
| Standard 192 | 48 | 79 | 81.08% | 32 / 1 | 165 | 53 |
| Standard 192 | 96 | 135 | 92.95% | 121 / 1 | 111 | 55 |
| Stress 96 | 24 | 7 | 67.36% | 0 / 1 | — | — |
| Stress 96 | 48 | 25 | 85.70% | 7 / 2 | 87 | 18 |
| Stress 96 | 96 | 62 | 95.68% | 42 / 0 | 71 | 37 |

Exactness requires all 256 readings, even if the program abstains. Acceptance separately measures willingness to act. At 96 probes, 14 of 70 withheld standard tables were exact. All 42 accepted stress tables happened to be correct then, with errors earlier. Prespecified utility gives +1 for an accepted exact table, −4 for any accepted error and 0 for abstention. Query budgets match and CPU costs are separate.

| Exact tables at probe 96 | Standard / 192 | Stress / 96 |
|---|---:|---:|
| Nearest neighbor | 0 | 0 |
| Minimum projection, unrestricted support, fixed random probes | 31 | 14 |
| Independent A–F | 119, 120, 112, 120, 110, 117 | 43, 42, 34, 38, 36, 38 |
| First joint flips | 123 | 40 |
| Second mixed | 129 | 44 |
| Second duel | 126 | 57 |
| Third without all three priorities below | 127 | 58 |
| Without small-table completion priority | 128 | 57 |
| Without low-dimensional exception priority | 129 | 59 |
| Without disagreement priority | 127 | 58 |
| Frozen third | **135** | **62** |

Against mixed on standard cases, version three gained 14 and lost 8. Unmeasured accuracy fell from 93.41% to 92.95%. Against removing all three priorities it gained 10 and lost 2. Contributions interact and cannot be added. Acceptance remains heuristic. The old four-switch solver used at most 24 probes and returned 20 correct and 141 incorrect tables, 30 contradictions and 1 abstention on the standard set. Its premise failed on most cases and its budget differed.

[By group](analysis/split.csv) · [Paired changes](analysis/deltas.csv) · [Supports and families](analysis/detail.csv) · [Raw traces](final/trace.csv.gz) · [Old solver](final/legacy.csv) · [Timings](final/cost.csv). On 288 devices, version three took 807.939 ms CPU and 1151.615 ms wall time including process and pipe interaction, about 2.81 and 4.00 ms per device. Exhaustive mode costs extra. These short single-machine measurements estimate scale only.

## How much of a refuted rule should survive?

After freezing the primary scores, the study took the falsely accepted table for device 70 and XORed a single reading with 1 at each of the 256 settings in turn. The actual device 70 belongs to this set. All variants depend on all eight switches. Exactly 96 exposed the exception within 96 probes. Until it appears the entire trajectory matches the original, so any deterministic adaptive policy along that path can visit at most 96 such positions. The remaining 160 devices are indistinguishable. The program wrongly accepted the original table for every one.

[Moving the exception](exception/single.csv) revealed a second failure. All 96 detected exceptions already forced at least five switches, yet only 15 tables were recovered exactly.

A [follow-up](mend.md) preserved measurement order and acceptance while reusing parts of the old explanation. The [Goodboy implementation](../../tests/open43/mend.boy) asks whether every cell of a projected table has a strict majority background reading. It compares estimated lengths using 8 bits for the background mask, 2 per cell and 10 per observed exception. Only decompositions shorter than listing every reading are tried. Later, corrections could depend on a separate switch set. Corrections consistent on the same local pattern can merge. Unseen corrections default to zero. The length ranking omits framing costs and claims no shortest encoding.

Version one solved 78/96 detected exceptions but dropped from 135 to 134 on I and J and from 62 to 61 on stress. It damaged complete local substitutions. Version two tries repair only on unaccepted hypotheses with remaining holes or a direct projection table. It reached 95/96. At setting 237 the exception appeared on the last probe. The program incorrectly extended it to 15 additional settings. Protecting existing substitutions blocked repair. Neither version fixed the 160 invisible exceptions. Point corrections alone also reached 95. All of these cases were now development data.

### Replication changed the conclusion

After [freezing again](mend.sha256), L and M supplied standard and stress groups under the same protocol. None of the 192 tables exactly duplicated the development cases, single-point variants or earlier five authors' tables. Of these, 177 depended on more than four bits. All versions received identical probes and acceptance flags. This replication remains separate from earlier held-out scores because device 70 informed the revision.

| At probe 96 | L exact / 96 | M exact / 96 | M unmeasured errors / 15,360 |
|---|---:|---:|---:|
| Original | 65 | 52 | 2,033 |
| Background plus point corrections | 65 | 50 | 1,979 |
| Composable corrections | 65 | 51 | 1,965 |

The revision never activated at the last checkpoint on standard cases. It activated 12 times on stress cases, generalizing a correction to a switch subset 4 times. It removed 68 cell errors but **gained no exact table and lost one**. Device 157 involved two interacting supplies. Local substitutions and voting previously filled its final four cells correctly. The new strategy treated nine observations as isolated exceptions and extrapolated 3 instead of 1 at 131, 139 and 163. The repair remains experimental. [inquire.boy](../../examples/inquire.boy) retains the first replication version. [Changes and errors](mend-summary/comparison.csv) · [Affected cases](mend-summary/switches.csv) · [Deduplication](mend-summary/fresh.csv) · [Trace](mend-test/trace.csv.gz) · [Cost](mend-test/cost.csv)

## Local replay

Run from the research root. The interactive examples need only the local toolchain. Full verification also needs the Python 3.11+ standard library and shasum. Choose an output directory that does not exist. The replay compares truths, query order, tables, acceptance and counterexamples, excluding timings. Compressed traces are compared after decompression. Compilation defaults to one job.

```sh
make -s -j1 kit
build/goodboy release build/inquire examples/inquire.boy
build/inquire < evidence/open43/analysis/replies.txt
build/inquire verify < evidence/open43/analysis/miss-replies.txt
nice -n 15 sh tests/open43/replay.sh build/replay-open43
```

The [entry point](../../tests/open43/replay.sh) links the [judge](../../tests/open43/judge.py), [independent audit](../../tests/open43/audit.py), [group statistics](../../tests/open43/report.py), [law checks](../../tests/open43/laws.py), [exception shifts](../../tests/open43/exception.py) and [follow-up](../../tests/open43/mend_eval.py). The [protocol](../../LANGUAGE.md) explains the reports. Experimental controls assemble frozen Goodboy sources and run without a model.

[Initial protocol](prompts.md) · [Replication protocol](replication.md) · [Follow-up protocol](mend-prompts.md) · [First groups](sessions.tsv) · [Replication groups](replication.tsv) · [Follow-up groups](mend-authors.tsv). Independent methods [A](A/REPORT.md), [B](B/REPORT.md), [C](C/REPORT.md), [D](D/REPORT.md), [E](E/REPORT.md) and [F](F/REPORT.md) use the common judge for their comparisons. Frozen manifests cover [one](first.sha256), [two](second.sha256), [three](final.sha256) and [follow-up](mend.sha256).
