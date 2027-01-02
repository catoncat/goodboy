# Learning from counterexamples in Goodboy 0.4.3-dev

The studies below distinguish three levels of evidence. Equivalence for every possible history needs an invariant. Equivalence on a finite domain can be checked point by point. A program that agrees with a sample can still be wrong elsewhere.

## Ranking candidates

A [214-byte scoring function](../../compiler/guide.h) ranks operands using necessary conditions. An operand of a maximum cannot exceed the target on any observation. A nonzero factor must divide the target. The remaining candidates are ranked by the number of direct matches. Removing the cosine term and extra weights left development results unchanged. Early ranking can displace simple correct answers.

| Same search engine, 16,000 attempts per task | Passed / 92 | Wrong | Abstained |
| --- | ---: | ---: | ---: |
| No extra guidance | 54 | 9 | 29 |
| DreamCoder recognizer, whole expression | 45 | 7 | 40 |
| Same network, mean per symbol | 44 | 7 | 41 |
| Goodboy scoring function | **61** | 7 | 24 |

[Study and reproduction](guide/README.md) · [Per-task results](guide/race.csv) · [Recognizer integration and retraining](../../tests/native43/reference/README.md)

The 214 bytes cover scoring alone. Search, synthesis, experiments and scoring together occupy 24,183 bytes, plus 2,276 bytes of learned operations. The comparison used the original `RecognitionModel` trained on 1,024 independently generated tasks. Both adapters inferred grammar probabilities from the same inputs. The Goodboy policy also reads subexpression values at these points. The experiment covers one component of [DreamCoder](https://arxiv.org/pdf/2006.08381).

Each solution had to pass 12 visible and 116 additional checks and compile and run as Goodboy code. Removing one training duplicate identified afterward leaves 60, 53 and 44 passes out of 91 for the compact policy, unguided search and whole-expression probabilities. Of these tasks, 64 share the development generator. On the 12 tasks from other domains, all three solved just two. The study establishes no general advantage across domains.

## Changing the search algorithm

[Five independent solvers across three rounds](field/README.md) varied representation, composition and search. The strongest first-round solver passed 78/92. On a separate set of 164 tasks, version C2 used 4,971 source bytes and passed 156 with eight errors, averaging about 134 µs of CPU time per task in warm batches. Search budgets varied. The timings measure batch search alone, excluding compilation and CompilerBench.

The [toolchain](../../LANGUAGE.md) includes the compact scorer and C2's subexpression matcher. It runs a trusted application, proposes a candidate and feeds counterexamples from independent verification into the next search. For observation 4 in the bicycle scheduler, (−1, 0) refuted the first guess. The revised [predict function](transfer/first/native-4.boy) matches throughout the bounded square. Run this in a clean source kit.

~~~sh
make -s kit
D=$(mktemp -d)
build/goodboy derive "$D/legs.boy" 28 4 tests/native43/apps/first.boy
printf '%s\n' -5 3 6 -2 | build/goodboy run "$D/legs.boy"
~~~

Expected outputs are 8 and 10. An independent author supplied two applications. The first was available for development. Each solver passed only 5/6 on the second. After that failure, a new path recovered rounding inequalities from the **entire grid** and reached 12/12 across both applications. Each generated integer function was recompiled and checked on 3,249 pairs. Inputs outside the square raise an error. These comparisons establish no equivalence for arbitrary side effects or complete business processes.

## What state is worth keeping?

- [Known historical formula](watch-results.md). The [parcel example](../../examples/parcels.boy) gives only an ordered-pair sum. The compiler derives prior total weight and checks initialization, append and readout using distributivity in a supported u32 fragment. Undo also needs every active event. Across 717,009 answers, paired CPU speedups over recomputation were 1.663×, 1.302× and 1.032×. The generated code did not consistently beat handwritten incremental code. The source-aggregate control simplifies [Opera, sections 4–6](https://www.cs.utexas.edu/~isil/opera.pdf). A prefix fallback may still scan history on every step.
- [Black-box readings](observer-results.md). Without access to counts, step numbers, the formula or the input array, the learner could branch from a common snapshot. Rational differences and coordinate transforms yielded an invertible encoding of n+1 and an append rule. After calibration it made zero errors in two runs of 2,048 steps. The probe and expression search were designed with prior knowledge of a difference identity for the mean. Finite observations cannot identify arbitrary black boxes uniquely.
- [Changing observations](orbit-results.md). One probe matched training transitions yet failed on 1,694 of 2,048 predictions. Replacing six branches with six consecutive steps exposed useful state in the energy-storage task. The displacement task needed [a probe from the next snapshot](lag-results.md). Across three freezes the first unseen applications scored **0/3**. Revisions solved new histories of the first two, while sliding windows and sealed containers remained unsolved.
- [Learning across tasks](growth/README.md). Under the [preregistered protocol](growth-plan.md), the learner was frozen before task 1. It passed 69 of 100, got two wrong and left 29 unsolved. Verified programs yielded parameterized fragments, persistent across processes and exportable as [ordinary functions](growth/library.boy). Read-only snapshots at 0, 10, 50 and 100 tasks solved 12, 12, 13 and 11 of the same 16 tasks, with 2, 2, 0 and 0 errors. After 100 tasks, the empty library, exact cache, composable whole programs, unbounded fragments, bounded fragments and disabled reverse lookup scored 12, 12, 13, 11, 11 and 6.
- [Deleting individual fragments](growth/omit.csv). Task 101 rose from 1,019 to 7,416 attempts. Task 102 combined two fragments into [min(x+1,abs(x−y))](growth/100-grow-102.boy) at attempt 12,983. Of 24 single deletions, removing either of those two alone caused failure within 16,000 attempts. The apparent dependency on task 110 failed this check. Causality here is specific to this search engine and budget.
- [Generated practice and policies](dream/README.md). Of 64 self-generated tasks, 41 passed and seven were wrong. Successful traces yielded [two executable ranking expressions](dream/policy). On 28 independent tasks the original library, replay and generated practice all passed 13. Adding the generated policy cut that to 10. A 48,000-attempt control passed 20 with two errors. Combined training and test CPU budgets were not matched exactly. The policy remains disabled by default.

## Reproduce from the research archive

Run from the extracted root. Ordinary builds and applications use the local toolchain. Some checks use Python 3 and retraining the optional recognizer requires additional dependencies. Run the scripts sequentially. They retain generated inputs, logs and binaries in temporary directories for inspection.

~~~sh
make -s -j1 kit
T=tests/native43
D=$(mktemp -d)
sh "$T/check_archives.sh"
nice -n 15 sh "$T/offline.sh" dist/goodboy-0.4.3-dev.tar.gz
nice -n 15 sh "$T/reproduce.sh" "$D/history"
mkdir "$D/growth" "$D/dream"
nice -n 15 sh "$T/growth.sh" "$D/growth"
nice -n 15 sh "$T/remove.sh" "$D/growth" > "$D/omit.csv"
nice -n 15 sh "$T/dream.sh" "$D/growth" "$D/dream"
cmp "$D/dream/policy" evidence/native43/dream/policy
~~~

[Source kit rebuild without Python](offline.log) · [Regression suite](verification.log) · [Three generations of discovery](reproduction.log) · [Scoring comparison](guide/README.md) · [Independent solvers](field/README.md)

The replay scripts restore versioned copies of changed files in historical manifests. Timings are specific to the original hardware and software. These experiments report no official leaderboard results.
