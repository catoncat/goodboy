# Learning when to use a planning method

A learned selector can reduce search substantially, but its decisions depend on features that can change while the solution stays the same. The offline demo retrains from recorded examples and shows both outcomes.

```sh
make -s -j1 kit
sh tests/practice43/demo.sh
```

[Writing practice tasks](../../design/PRACTICE.md) · [Learner](../../compiler/remember.boy) · [Planning methods](../../compiler/experience.boy) · [Demo output](demo.txt)

## What changed after nine slide tasks?

An earlier exercise took portrait and landscape [slides](../../tests/action43/independent/2/slides.boy) from either end of a cartridge for scanning. The final task remotely calibrated [four miswired exhibit labels](../../tests/practice43/final/final2/README.md). The tasks shared no names, actions, replies or solutions.

Retraining on 553 records with and without the nine slide exercises changed the selected method for all 24 exhibit inputs. Cost includes auxiliary tables.

| Practice | Method | Checks | Expansions | Calls to step | Estimated cost |
| --- | --- | ---: | ---: | ---: | ---: |
| Nine removed | Solve first from one known initial state | 372,474 | 51,980 | 3,456 | 536,769 |
| All records | Build a graph and compute minimum time to goal per state | 244,684 | 27,759 | 3,456 | 311,840 |

If a known state cannot meet the deadline even with perfect information, a controller cannot guarantee success from every state. Precomputing this fact lets the search prune branches repeatedly.

The [learned tree](final/course.mem) first splits on whether the number of actions exceeds seven. Exhibit calibration has six. Adding one unusable button preserved the choice. Adding two reversed it. All 24 conclusions stayed the same and the 18 feasible programs were byte-identical. With eight buttons the graph method required 260,568 checks, yet the selected method made 393,182. See the [padding control](padding.txt).

The [native diagnostic](../../tests/practice43/challenge.boy) needs only the memory and new rules. It increments the reported action count until selection changes and runs both methods on the original problem. Estimated cost rose from 13,563 to 23,669 for one exhibit and fell from 2,557 to 99 for a cutter. The [trace](challenge.txt) measures costs on the original instances. The padding control also measures actual search with extra actions. These post hoc findings did not update the frozen selector.

For the [two-roll cutter](../../tests/practice43/final/final4/README.md) with input `8 11 6 2`, five pieces totaling 15 cells exceed either roll. Five cuts and at least one roll change require seven ticks. A six-tick guarantee is impossible. Testing one initial state rejected the task in 45 checks. The learned method first built a graph and spent 1,010 checks, about 22 times as many.

## Isolating learning from search improvements

Each of three rounds was frozen before testing. Unsealed tasks were eligible for training only in the following round. Independent authors knew the interface and project context. Learned performance did not determine which tasks to include, though some first-round inputs passed an initial capacity filter. Parameter variants within families are correlated. The final 106 inputs cover only four new mechanisms. See the [protocol](protocol.md).

| Round | Training records | New inputs | Result |
| --- | ---: | --- | --- |
| [First](first/results.txt) | 292 | 143 in five families | Relative-cost learning increased expansions from 108,447 to 120,139 within the same engine. The best fixed method in hindsight used 50,019. Comparing against 232,611 in the original path would confound learning with implementation changes. |
| [Second](confirm/results.txt) | 435 | 118 in three families | A one-step probe and expansion objective reduced expansions versus training-selected method 16 from 73,834 to 71,181 but increased checks from 716,464 to 977,586. Six-run CPU was [almost unchanged](confirm/timing.tsv), 1,161.927 to 1,162.214 ms. |
| [Third](final/results.txt) | 553 | 106 in four families | Removed the probe, added five graph methods and charged for construction, sorting, hits and rule execution. Fixed and learned policies used identical candidates and counters. |

The first two reports list expansions, checks, calls and budget charges, with wins against method 0 measured by expansions. Round 3 compares estimated costs. Different objectives preclude treating the results as one learning curve.

## Final accounting

| Method | Estimated cost | Checks | Expansions | Calls to step | Six-run CPU ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original path 20 | 6,161,601 | 5,850,698 | 231,465 | 79,438 | 1,462.050 |
| Shared cache 0 | 1,877,997 | 1,569,080 | 110,438 | 73,639 | 1,162.060 |
| Fixed 15, lowest training cost | 1,547,269 | 1,267,252 | 85,168 | 69,167 | 1,111.065 |
| Prespecified shuffle | 1,547,269 | 1,267,252 | 85,168 | 69,167 | 1,104.252 |
| Learned from 553 records | **1,330,541** | **1,130,777** | **65,045** | 78,720 | 1,047.584 |
| Fixed 21, lowest test cost in hindsight | 1,413,789 | 1,179,312 | 68,905 | 111,178 | 1,043.342 |

Method 20 is the old path inside the current toolchain, with shared counters. Estimated cost adds one for each per-state check, actual expansion, step call, context sorted, cached transition hit and graph seed check. Forward and reverse graph scans and expansions count toward their respective totals. Expensive calls can change real timing substantially.

Against fixed 15, learning cut estimated work by 14.01%, checks by 10.77% and expansions by 23.63%, while increasing calls by 13.81%. Of 106 inputs, 38 improved, 48 tied and 20 regressed. The selector chose 15 for 48 and 21 for 58. No method exhausted the budget. [Per-input results](final/trials.tsv) · [Training records](final/course.txt) · [Training log](final/training.log)

| Mechanism | Inputs | Feasible / no guarantee | Fixed 15 cost | Learned cost | Saved |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Library scheduling](final/final1.log) | 30 | 16 / 14 | 744,862 | 744,862 | 0 |
| [Exhibit labels](final/final2.log) | 24 | 18 / 6 | 536,769 | 311,840 | 224,929 |
| [Sliding sorter](final/final3.log) | 25 | 19 / 6 | 87,865 | 89,148 | −1,283 |
| [Two-roll cutter](final/final4.log) | 27 | 18 / 9 | 177,773 | 184,691 | −6,918 |

Without exhibits, cost rose 0.81% and expansions rose 12.35%. The sum of per-input median latencies to first question or completion fell only 0.49%. One family accounts for the overall advantage.

On macOS 27.3, Apple Silicon and Apple clang 21.0.0, each input and method ran six times in rotating order. Each process started with closed standard input. Checks covered exit status and first output. Wall time ended at the first question, completion or silent exit. CPU includes user and system time to process exit, excluding compilation, training and human replies. Learning beat 15 on CPU in all six rounds, saving 5.71% overall. Against 21, total CPU rose 0.41% and wall time won only twice. Initial course generation and retraining took about 19.8 s, exceeding savings on this set. [Raw timings](final/clocked.tsv) · [Summary](final/timing.tsv) · [Audit](clockaudit.txt)

## Quantity and content of experience

Version 93 used progressively longer courses against the same 106 inputs. See [course order](final/growth.tsv) and [all 13 measurements](final/results.txt).

| Records | Cost | Checks | Expansions |
| ---: | ---: | ---: | ---: |
| 6 | 1,942,806 | 1,626,501 | 107,663 |
| 292 | 1,413,789 | 1,179,312 | 68,905 |
| 435 | 1,704,722 | 1,400,041 | 99,329 |
| 475 | 1,367,748 | 1,173,698 | 64,494 |
| 513 | 1,321,482 | 1,127,861 | 63,062 |
| 553 | 1,330,541 | 1,130,777 | 65,045 |

The preregistered 553-record result stands despite nonmonotonic progress. The following checks were post hoc.

- [Leave one training family out](ablation.txt). Removing 256 small tables changed the tree but no final choices. Removing 45 return-cart exercises changed 81 selections and raised cost to 2,129,534. Removing nine slide exercises affected only exhibits. Removing the last 40 inputs helped slightly. Each effect depends on retaining the other 12 families.
- [64 extra permutations](permutation.txt). Shuffle only the pairing between features and the 25-method score vector, preserving the best fixed training method. Every shuffle cost more than the original pairing. Minimum 1,374,149, median 1,547,269. The 63 distinct memories produced just seven selection patterns, so this supplies no independent significance estimate.
- [Symmetric corridor](reversal.tsv). Training sets differed only in the side of the fault. An early version reduced expansions from 132 to 64 over 16 matched inputs. Opposite experience raised them to 200. Search order changed causally, with zero average gain across sides.
- [1,500 development tables](development.txt). Leaving each of four mechanisms out in turn reduced cost from 377,849 for the training-fold fixed choice to 349,804 learned. Fixed 21 chosen afterward cost 336,488. This cross-validation is separate from the final test.

## Learning executable methods

The main selector chooses among 25 predefined methods. A separate [loop induction experiment](../../tests/practice43/loops/README.md) infers action roles, repeated segments and size-dependent parameters from four successful traces and emits a Goodboy loop. The two action types, segmentation, linear relationships and grouping are supplied.

For an eight-sided display, the original solver exhausted capacity. Checking a generated 63-step, zero-question plan from all starts took 2,090 checks. An independent judge accepted all 24 action permutations. Allowing one extra tick in the seven-sided case preserved feasibility but exposed a smaller legal initial action that the program missed. The loop generates candidates without guaranteeing optimality or tie-breaking. [Measurements and counterexample](loops.txt)

A [counterexample-ordering study](../experience43/README.md) improved from 47 to 51 solved under a fixed read budget after 100 tasks. All gains came from relays, another case of transfer concentrated in one family.

## Reproduction

From the project root, `nice -n 16 sh tools/verify-practice.sh` regenerates 553 records, compares 2,756 final trials, repeats ablations, shuffling and button padding, audits timings and runs four judges. It compiles serially and cleans temporary files. See the [full run](verification.log) and [source kit without Python](offline.log). Packaging was tested on macOS ARM64 only.

For individual stages, use fresh directories. The first three commands need no Python. The remaining judges use Python 3 with assertions enabled.

```sh
make -s -j1 kit
make -s -j1 practice-test
sh tests/practice43/demo.sh
(
  set -eu
  d=$(mktemp -d)
  trap 'rm -r "$d"' EXIT
  p=tests/practice43
  e=evidence/practice43
  python3 -B "$p/train.py" "$d/one"
  python3 -B "$p/evaluate.py" "$d/a" --course "$d/one"
  python3 -B "$p/accumulate.py" "$d/two"
  python3 -B "$p/evaluate.py" "$d/b" --course "$d/two" --confirm
  python3 -B "$p/effort.py" "$d/three"
  python3 -B "$p/final.py" "$d/c" --course "$d/three"
  cmp "$d/three/course.mem" "$e/final/course.mem"
  cmp "$d/c/trials.tsv" "$e/final/trials.tsv"
  python3 -B "$p/run.py" "$d/raw.tsv" --final --summary "$d/timing.tsv"
  python3 -B "$p/clockaudit.py" "$e/final"
)
```

In [round 1](first/validation.log), controllers and generated programs each replayed 1,358 paths. Round 2 covered [covers](confirm/confirm1.log), [dance](confirm/confirm2.log) and [equipment recovery](confirm/confirm3.log). Final verification included 1,634 complete controller paths and 898 standalone plan paths, including samples from two families. Worlds overlap. Checks include infeasibility, ties, interrupted input, unknown replies and capacity retries.

```sh
p=tests/practice43
m=evidence/practice43/final/course.mem
python3 -B "$p/check_first.py"
for i in 1 2 3; do python3 -B "$p/confirm/confirm$i/judge.py"; done
python3 -B "$p/final/final1/judge.py" build/goodboy "$m" --plans
python3 -B "$p/final/final2/judge.py" build/goodboy "$m"
python3 -B "$p/final/final3/judge.py" --memory "$m" --plans
python3 -B "$p/final/final4/judge.py" build/goodboy "$m"
python3 -B "$p/differential.py" --all
python3 -B "$p/graph_verify.py"
python3 -B "$p/replay/check.py"
python3 -B "$p/flight93.py"
python3 -B "$p/ablate.py"
python3 -B "$p/permutation.py"
python3 -B "$p/padding.py"
python3 -B "$p/reversal.py"
sh "$p/loops/run.sh" check
```

[Full policy trees](differential.txt) and [graph accounting](graph.txt) each checked 26 methods on the same 1,500 tables for 39,000 checks each. A further [980 tables](replay.txt) checked stepwise decisions. These are correctness checks.

Verify the current version with `shasum -a 256 -c evidence/practice43/final.sha256`. In two separate scratch copies run `patch -p1 < evidence/practice43/first.patch` or `patch -p1 < evidence/practice43/revised.patch` and check the corresponding `.sha256`. Keep restorations out of the working directory. The current evaluator adds two zero probe columns and a method 16 summary to the first report. All common fields of the original 3,003 rows agree.
