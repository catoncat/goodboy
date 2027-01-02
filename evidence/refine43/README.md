# Challenging a learned selector with equivalent plans

Goodboy identified a verifiable class of edits to solved conditional plans, exposed costly method switches and turned counterexamples into executable selection rules. **Three evaluations found no consistent savings on unfamiliar tasks.** Reweighting the same original exercises accounted for most of the final improvement. This work remains experimental and leaves the default toolchain unchanged.

[Example](../../design/REFINE.md) · [Demo](demo.txt) · [Verification](../../tools/verify-refine.sh) · [Previous baseline](../practice43/README.md) · [Finite-state study](../invariant43/README.md)

Two different problems arise. First, find global action deletions and deadline reductions preserving the complete answer. The method searches 512 supplied checkers, generates examples, rejects inconsistent programs and computes valid ranges. It uses predefined rules for time bisection, original action IDs and interpolation. Second, select an inexpensive search method. Equal answers need not imply equal costs, so both representations must be measured. The learner chooses splits, thresholds and leaf methods from 25 supplied candidates, features and an objective. Each evaluation uses a fixed, offline implementation.

## 1. Learning a deletion test

The first 80 tables from the [generator](../../tests/refine43/judge.py) supply rules and deletion proposals. Independent cold solves generated 1,571 labels. After eight counterexamples the [native learner](../../tests/refine43/law/law.boy) isolated candidate 287. It checks the actions used on every reachable path of the existing plan. It requires a solved instance.

| Verification | Result |
| --- | --- |
| [Native](law.log) and [independent](independent-law.txt) teachers | All 5,511 comparisons on another 240 tables agreed. Excluding already infeasible cases and empty deletions left 722 preserved and 2,055 changed. |
| [Full trees](trees.txt) | 7,082 policies on 320 tables. Comparing just the first step and worst query count misses 197 changes. |
| [Native ranges](cert.txt) | 41,331 interior points and 1,176 outside boundaries, 42,507 trees total |
| [Independent enumeration](rectangle.txt) | 4,096 tiny and 163 larger tables, 78,428 points, 646,015 pairs of restrictions |

Fix deterministic rules, starts, goals, parameters, action IDs and tie order. Deleting actions shrinks the feasible set. If the canonical plan remains available, deletion cannot introduce a better plan or an earlier tied action. Applying the same argument on each reachable branch preserves the entire answer. If the original and tightest point give the same plan, all intermediate subsets and budgets do too. A deadline shorter than any actual path breaks equality. See [assumptions and counterexamples](../../tests/refine43/law/README.md).

The [probe](../../tools/refine43/probe.boy) uses a [temporary adapter](../../tools/refine43/adapter.awk) to preserve IDs in a trusted library copy at compile time. Author source and command parameters stay unchanged. At least one action must remain. The solver rechecks joint deletion, falling back to individual deletions on failure, computes the time bound, then independently resolves both the tightest point and the specific method switch. Unknown results cannot certify equality. Pairs with two proven infeasible outcomes contribute only to diagnostics.

A [deliberately bad checker](rejected.txt), 256, accepts all deletions. A nine-minute delivery would retain only a ten-minute collection point. Rechecking rejected that proposal and individual trials removed only the collection point, retaining tide observation and both docks. Reproduce with `build.sh --law FILE` and a single line containing `256`.

Across 553 exercises, [exhaustive deletion](study/exhaustive.txt) and [learned checking](study/pairs.txt) agreed on boundaries, selections, features and 29,425 individual costs. Cold solves for range discovery fell from 5,996 to 2,006. Including one original solve and two checks per task gives 7,655 versus 3,665. Both require 29,425 method trials. These totals exclude example generation, learning, original-tree traversal and compilation. A direct traversal could also collect used actions and longest paths. No comparison establishes superiority over that simpler method.

## 2. First evaluation

[Protocol](protocol.md) · [Freeze](frozen.sha256) · [Results](exam.txt) · [Costs](held/trials.tsv)

Of 553 exercises, 391 had a guarantee and 362 admitted a nontrivial equivalent edit. The diagnostic minimizes deletions plus ticks removed, breaking ties by fewer deletions and restoring available actions by ID. All 56 feasible method switches required only deletions. [Accounting](counts.txt) found the original method cheaper in both representations 48 times and the alternate cheaper in both eight times. Rankings never reversed. These cases targeted the old selector and cannot measure generalization.

The [rebuild](../../tools/refine43/rebuild.boy) groups the original, nearest switch and tightest endpoint, deduplicating and excluding infeasible edits. The 553 groups contain 961 rows. Subtract each row's cheapest of 25 costs, take the largest excess in each group and minimize the sum. A depth-two tree greedily tests features and thresholds at the root, left and right, evaluating 625 method pairs per split with at least two groups per side. Original rows reproduce version 93 byte for byte. Edited rows shift the [root threshold](study/rebuild.trace) from seven actions to five.

| 69 new inputs | Cost | Checks | Expansions | Rule calls |
| --- | ---: | ---: | ---: | ---: |
| Previous | 236,727 | 141,497 | 15,171 | 70,275 |
| Rebuilt | 277,304 | 160,937 | 21,406 | 70,180 |
| Repeat 56 originals | 143,027 | 93,194 | 8,648 | 38,426 |
| Fixed 15 | 184,067 | 112,357 | 15,217 | 37,970 |
| Fixed 21 | 430,263 | 251,151 | 29,375 | 126,884 |

Original cost rose 17.1% with 51 ties and all 18 regressions in dual tanks. Repetition helped only the flash family. Cost fell from 97,112 to 61,761 on 54 feasible tight endpoints. Across all action-count and deadline combinations, tasks with switches rose from 16 to 28 and summed worst excess between originals and endpoints rose from 137,170 to 138,448. Lower edited costs failed to predict original performance. See [hiding the action count](../../tests/refine43/NO-ACTION.md) and [partial augmentation](exam.txt).

## 3. Second evaluation

[Protocol](second-protocol.md) · [Freeze](second.sha256) · [Results](second.txt) · [Costs](sealed/trials.tsv) · [Family exclusions](counts.txt)

Adding the first 69 cases yielded 622 groups and 1,099 rows. The same tree and loss gained [16 candidate features](../../tools/refine43/FEATURES.md). A path accessing them triggers one probe charged one check and one real rule call for every unique initial state and remaining action pair. Search cannot reuse this cache. Original-only training produced identical memories with and without probes. Paired training first tests [the proportion of legal pairs](probe/paired.trace), branching left when the floor of 64 times that ratio is ≤61. The right branch measures how many starts one observation eliminates under the worst reply.

| Family | Originals | Paired | Fixed 21 | Paired wins / ties / losses |
| --- | ---: | ---: | ---: | ---: |
| Loading, 22 | 502,652 | 366,582 | 357,808 | 20 / 0 / 2 |
| Inventory cart, 20 | 42,853 | 41,858 | 39,778 | 5 / 0 / 15 |
| Film, 22 | 25,707 | 28,843 | 21,416 | 0 / 0 / 22 |
| Total | 571,212 | 437,283 | 419,002 | 25 / 0 / 39 |

- Estimated cost fell 23.4%, checks 434,033 → 367,961 and expansions 35,823 → 21,252. Probing 6,604 pairs increased actual calls from 9,075 to 15,718. Excluding loading, cost rose from 68,560 to 70,701.
- The original five features cost 568,137. Ungrouped training cost 508,661. Fixed 21 beat the rebuilt selector on every input. Even free probes leave a 5,073 gap. Fixed 21 had been costly in round 1.
- For 39 feasible cases with distinct endpoints, switches between endpoints fell from 23 to zero. Worst excess fell from 96,286 to 35,758 versus 24,998 for fixed 21. Endpoint agreement does not establish invariance between endpoints.

## 4. Relearning with the same fitter

[Protocol](last-protocol.md) · [Freeze](last.sha256) · [Challenges](siblings.txt) · [Retest](rediscover.txt) · [Family results](last.txt) · [Costs](final/trials.tsv)

A new challenge keeps action count and deadline fixed while exchanging which optional actions remain. Search tries single deletions and single restorations separately at each level, stopping at the first switch relative to the first variant. It adds the original and two measured variants only if both rechecks pass and the same method strictly wins on each. This bounded search omits many subsets. Round 2 test tasks stayed out of training.

Of 622 old inputs, 364 qualified, 91 switched and 87 exposed a strict disadvantage. Adding [new examples](renew/new.txt) to the [same fitter](../../tools/refine43/fit.boy) gave 709 groups and 1,360 rows. [Repeating the selected groups](renew/replay.txt) gave 709 groups and 1,295 rows with identical group weights. Both [new data](renew/new.trace) and [replay](renew/replay.trace) split first on new one-step destinations as a fraction of the union of observed states. The second right split and leaves differed. The challenge found 53 disadvantages after training, 20 repeated and 33 newly exposed. In the eligible known second set errors rose from zero to two.

| 46 new inputs | Cost | Checks | Expansions | Rule calls |
| --- | ---: | ---: | ---: | ---: |
| Previous paired | 1,181,226 | 1,089,754 | 39,442 | 21,449 |
| Actual counterexamples | 663,482 | 614,222 | 14,098 | 21,141 |
| Replay selected groups | 658,961 | 610,002 | 14,139 | 21,272 |
| Originals from 622 groups | 655,785 | 611,004 | 14,477 | 16,719 |
| Fixed 15 | 660,624 | 615,297 | 14,774 | 16,704 |
| Fixed 21 | 272,336 | 235,352 | 11,503 | 19,856 |

Relative to the previous policy, estimated cost fell 43.8% and checks 43.6%, with 29 wins, six ties and 11 losses. Removing any one family preserved the cost improvement. Against replay, actual counterexamples cost 4,521 more with 4,220 extra checks, six wins, 35 ties and five losses. Stations and cartridges tied. All differences came from folded tape. **The improvement cannot be attributed to the content of the edits.**

### Post hoc control for example selection

[Script](../../tests/refine43/random_replay.py) · [64 samples and fitted memories](random.txt)

With the same 46 known tests and fitter, sample 87 of 364 eligible groups without replacement and increase only their original weights. A second control matches the selected family quotas. Both use the same deterministic ordering for indices 0–31. Goodboy fitted each memory. Python evaluated branches against the frozen per-method table, charging probes along the selected path.

| Sampling | Minimum | Median | Maximum | Targeted replay wins / ties / losses |
| --- | ---: | ---: | ---: | ---: |
| Equal count | 270,763 | 1,181,226 | 1,185,828 | 26 / 0 / 6 |
| Family quotas | 270,763 | 1,181,226 | 1,205,676 | 28 / 0 / 4 |

Targeted replay cost 658,961. Controls produced five and six distinct memories, seven total after deduplication. Of 64 runs, 35 reproduced the previous memory exactly. Some random memories cost much less. Targeted replay won every cartridge comparison but lost 24 and 25 folded-tape comparisons. These correlated tests suggest an example-selection hypothesis for independent evaluation. They did not select a replacement policy.

## 5. Reproduction

The [verification log](verification.log) reproduces all memories and three sets of per-method costs. In a subsequent standalone check of `worn 7 LR`, one launch missed a five-second first-output deadline. Without changing any conditions, regenerating and launching the same program 18 times returned the expected instruction every time. The family and all nine program groups passed on replay. The timeout remains unexplained.

Run from the project root with Python assertions enabled. Compilation and recomputation run serially in temporary directories cleaned on normal exit.

```sh
make -s -j1 kit
nice -n 16 sh tools/verify-refine.sh
# Replay all nine application groups with their recorded memories.
nice -n 16 sh tools/verify-refine.sh --products-only
# Post hoc sampling control.
nice -n 16 python3 -B tests/refine43/random_replay.py | cmp - evidence/refine43/random.txt
```

- Verification checks the [previous freeze](../practice43/final.sha256) and three manifests above, then regenerates cases, edits, training and cost tables. The default runtime and compiler are unchanged. Digests verify contents alone.
- Native Goodboy handled formal selection, solving and retraining. Independent [round 1](study/reference.txt) and [round 2](probe/reference.txt) checks reproduced splits and memories. Another 163 feature cases covered 4,096 successors, hash collisions, ID mappings and existing counters.
- [Path verification](../../tests/refine43/paths/README.md) separately solved 64 originals and 39 distinct feasible endpoints from round 2. Across 25 candidates, 2,575 runs agreed on 28,800 paths and 174,725 action IDs. Including the baseline, 2,678 cost records agreed. This covers only those 103 instances.
- Round 1 [flash](held/blind1.log), [dual-track labels](held/blind2.log) and [tanks](held/blind3.log) covered 662 controller paths and 548 standalone paths. Round 2 [loading](sealed/sealed1.log), [cart](sealed/sealed2.log) and [film](sealed/sealed3.log) checked the same 648 paths through both interfaces. Round 3 [station](final/final1.log), [cartridge](final/final2.log) and [folded tape](final/final3.log) checked 386 controller paths. Proven infeasible counts were 15, 18 and 11. The 179 inputs cover nine mechanisms with correlated variants. Authors knew the project context.
- [Cost](../../design/PRACTICE.md) adds checks, rule calls, expansions, sorting participants, cache hits and graph seeds. It omits memory, hashing, feature arithmetic, training and compilation. Failed attempts and retries count during evaluation. Baseline exhaustion stops the comparison. Training applies a fixed penalty for exhausted methods. Original test inputs required no retries. The best method depends on the representation's actual deadline. Losses across different training groups and objectives are not directly comparable.
