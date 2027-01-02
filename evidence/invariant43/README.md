# Can equivalent problems expose a bad search policy?

A transformation can preserve every valid solution and still make the solver slower. Goodboy found examples of that mismatch and retrained its search policy. After eight rounds, the revised policy solved **32 of 48 pairs** within budget. The old policy solved **33**. No new pair was gained.

[Run the study](../../tests/invariant43/recheck.sh) · [Example output](demo.txt) · [Search tools](../../tools/invariant43/README.md) · [Local replay](replay.html)

## One counterexample

A controller must send the same button sequence from any possible initial position. In lesson 31, 24 start states map to two destinations, with 16 mapping to the more frequent one. A learned rule compares the number of destinations times the largest multiplicity, minus the number of constrained starts, with 12.

The learner generated two more positions and proved that the original conditions implied a new requirement. Adding it preserved exactly the same successful and unsuccessful words. The feature changed from 8 to 23.

| Input and choice | Policy | Reads to find `acdead` |
| --- | ---: | ---: |
| Original | 449 | 12,968 |
| Rewrite, keep the original choice | 449 | 13,058 |
| Rewrite, select again | 411 | 42,944 |
| Rewrite, select after retraining | 167 | 17,960 |

The rewrite alone cost 90 reads. Choosing a different strategy added 29,886. Retraining recovered much of the loss but still exceeded 16,384 reads. Run `sh tests/invariant43/demo.sh` after building the kit. The automatic rewrite appears as g4 in the [trials](rebuild/attacks/trials.csv). An independent [one-condition control](../../tests/invariant43/critique/NOTES.md) took 12,994 and 42,923 reads.

## What is proved?

The research implementation defines the task semantics, primitive transformations, proof procedures, search space and cost function. Goodboy programs perform the learning and repeated challenges offline. Python generates test cases, judges the results and summarizes data. These capabilities belong to the programs in this study.

1. **Equivalent wiring.** For two states, two buttons and two fixed destinations, the solver tested 7,529,536 wirings on 64 worlds. Only identity and `[3,1,7,5,11,9]` survived equivalence for words of arbitrary length. An independent prefix search agreed. Of 729 extensions to three states, one passed all 19,683 worlds. This recovers state renaming. The general interpretation of the permutation was supplied separately. [Wiring controls](../../tests/invariant43/syntax/README.md)
2. **Equivalent states.** Start with a class for each named destination and one for all other states. Split classes whenever a button leads to distinguishable successors. At convergence, states in one class agree on reaching each target after any common suffix. Rewiring or merging changed 92 of 100 lessons. All 93,600 rewrites of 46,800 small worlds passed an [independent equivalence check](../../tests/invariant43/check.py). Testing only immediate observations produced 9,780 failures.
3. **Indistinguishable selection rules.** Two candidate rules made identical choices on the original course, each using 235,137 reads. One compared buttons × constrained starts − states with 76. Replacing states with maximum multiplicity and changing the threshold to 84 removed 11 choice reversals. Reads on the rewrites fell from 355,710 to 297,836, yet 87 search counts still changed. [Independent analysis](../../tests/invariant43/auditgate/README.md)
4. **Implied requirements.** Construct a small graph and enumerate synchronized reachable pairs. If satisfying an old condition always reaches one specific destination in the new graph, that destination is an implied requirement. Of 23,961 proposals on 100 lessons, 2,274 were proved and 295 used. The 93 changed choices included 51 improvements and 42 regressions, adding 37,330 reads overall. [Cost breakdown](rebuild/learned.txt) · [Per-task results](rebuild/attacks/summary.csv)

A shallow check on lesson 71 accepted all 9,841 words of length at most eight. The first disagreement was the length-nine word [`caaabacbb`](../../tests/invariant43/truncate/NOTES.md). Removing several individually redundant requirements at once also failed on 46 of 158 tasks because of circular dependencies. The [removal test](../../tests/invariant43/implications/README.md) rechecks each step.

## Held-out results

Each instance allows 50,000 transition-table reads. A correct result is the lexicographically first shortest word or a proof of impossibility. Exhaustion counts as unsolved. Each original and its rewrite form one pair. These internal sets differ in difficulty. Some authors had reviewed earlier versions. The first 76 arrived before the first freeze, with another 48 after the core was fixed. Later rounds used fresh sets.

| Set | Policy | Original | Rewrite | Both |
| --- | --- | ---: | ---: | ---: |
| 76 | Prior 124 | 67 | 59 | 57 |
| 76 | Fixed 167 | 68 | 65 | 65 |
| 76 | First revision g4 | 63 | 59 | 59 |
| 76 | 167 with state merging | 68 | 68 | 68 |
| 72 | Prior 124 | 66 | 68 | 65 |
| 72 | Retrain on originals r0 | 65 | 68 | 65 |
| 72 | g4 | 64 | 65 | 63 |
| 72 | Full retraining r3 | 64 | 64 | 62 |
| 48 | Prior 124 | 37 | 37 | 33 |
| 48 | Latest round only | 36 | 38 | 33 |
| 48 | Retain worst gains | 36 | 35 | 32 |

On the first set, g4 gained two originals and lost six. On 48 additional camera and film tasks, both methods solved 33 originals. The prior and revised methods solved 30 and 26 rewrites respectively. [First set](primary/summary.csv) · [Additional set](further/summary.csv) · [Keep the original method](../../tests/invariant43/debt/README.md)

The [second revision](../../tests/invariant43/SECOND.md) compared each leaf with the cheapest fixed policy from training. It removed the largest gain in each of four representations and maximized the minimum remainder. The selected rule used policy 41 if buttons squared minus maximum multiplicity was at most seven, otherwise 167. Without extra requirements it selected 40 or 167 based on whether constrained starts minus maximum multiplicity was at most two. Retaining the largest gain made no difference here.

Only eight of 72 rewrites changed choices, all on a two-axis aperture. Seven improved. Task 19 fell from 54,742 to 13,005 reads for `aeeeeeebd`. Task 18 rose from 9,267 to 21,437. With two million reads all methods solved all 72. On originals r3 used 1,405,287 reads against 1,337,375 for the prior policy. On rewrites it used 1,193,400 against 1,268,164. [Comparison](rebuild/final/summary.csv)

## Eight challenges

Targeting r3 on the 100 lessons changed 73 choices. Of these, 35 improved and 38 regressed, adding 63,941 reads. The [next experiment](../../tools/invariant43/session/circle.boy) ran eight rounds without external changes. The learner selected a condition to challenge, generated certified extra requirements, measured performance and refit the decision rule.

One version [retained the worst observed gains](session/keep.txt). The other [used the latest challenge](session/forget.txt). On the 15 shared challenges, retaining history cost 3,955,301 reads against 3,759,453. With one additional challenge from each version, all 1,700 pairs passed independent equivalence checks. [Cross-replay](session/envelope.csv) · [Final pairs](session/comparison.csv)

The [eight checkpoints](session/readback.txt) explain the regression. Some intermediate versions gained A17 or A23 while losing A2. The final version kept the loss and neither gain. With the cap lifted, both solutions for [A2](session/answers.csv) were `beaecad`. The original used 26,011 and 10,512 reads, the final version 54,586 and 61,514. Despite that loss, total reads over all pairs with the relaxed cap fell from 4,428,976 to 4,390,554. Aggregate work and per-task success can move in opposite directions. This diagnosis was performed after evaluation.

## Controls and cost

- Later verification resolved 24 previously inconclusive pairs from the extra 48 and eight from the next 72 using [closed components](../../tests/invariant43/extended/NOTES.md) and [bidirectional implication](../../tests/invariant43/confirm/NOTES.md). No training data changed.
- On 125 previously seen [cave goals](../../tests/invariant43/transfer/README.md), policy 124 solved 99 originals and 86 rewrites. The revision solved 110 of each but always took the same branch. Removing state merging reduced the totals to 98 and 83.
- Simply duplicating rows or requiring a nonempty word reproduced 314 identical branch changes. The learned feature only saw counts. [Negative control](../../tests/invariant43/forge/NOTES.md)
- The two training runs used 485,037,374 and 658,319,047 transition reads. Single local runs took roughly 1.40 and 1.73 s with peak memory near 97 and 147 MiB. These counts exclude some search, compilation and setup. On the original test sets the median [first-round times](primary/timing.csv) were 4.97 and 4.98 ms, and [second-round times](rebuild/final/timing.csv) were 3.21 and 3.33 ms. Five alternating runs timed four batches per process, including startup. These differences do not establish a speedup.

## Reproduce

The first command needs no Python. The second rebuilds the study, and the third also checks old maps, equivalence and controls. The last command reports the archived checkpoints.

```sh
sh tests/invariant43/recheck.sh --demo
sh tests/invariant43/recheck.sh
sh tests/invariant43/recheck.sh --all
python3 -B tests/invariant43/readback.py
```
