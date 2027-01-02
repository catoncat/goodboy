# Testing a learned search rule

The [search method selector](PRACTICE.md) has a weakness. It can choose one method when it sees nine actions and another when only seven remain. Has it learned something useful, or has it memorized how many buttons each kind of exercise usually has?

The program first finds actions it can remove from a problem it already knows how to solve. It then checks whether the old rule changes its choice, measures the cost and learns again. **A fresh solve can disprove any proposed edit.** These experimental tools run separately from the default compiler. Try the complete small example from the repository root.

```sh
make -s -j1 kit
nice -n 16 sh tests/refine43/demo.sh
```

The [demo](../tests/refine43/demo.sh) starts with rule tables containing no answers and learns a deletion criterion locally. It then fits the selector again from archived practice records, searches for counterexamples in two rounds, and compiles and runs a standalone action plan. This takes only Goodboy and the local toolchain. No Python, network connection or live model is needed. The slower [full verification](../tools/verify-refine.sh) also regenerates the practice and test records. It uses the Python standard library to run batches, implement an independent solver and check the results.

## What counts as the same answer?

Suppose the original plan starts with action 0 and then uses button 2. After removing button 2, the solver can use button 3 instead. Both plans ask zero questions and start with the same action. Those two numbers alone miss the change.

For every starting scenario we require **the complete action sequence, every question and reply, termination and the worst-case question count** to match. Ties at each step favor the lowest original action ID. In a fixed deterministic model, the initial state and sequence of original IDs uniquely determine the replies, elapsed times and successors. The checker can therefore compare the actual ID sequences for each start, one entry at a time.

Two refusals match only when both solves prove that success cannot be guaranteed. Edits producing this result stay out of paired training. Exhausting resources always leaves the result unknown.

The [native probe](../tools/refine43/probe.boy) solves the original problem and the one with actions removed separately, then checks whether the answers match. The [learner](../tests/refine43/law/law.boy) tries 512 short programs in order of increasing complexity. They can inspect silent actions or questions and follow the first reply, the other replies, both or neither. One candidate missed the second reply. That branch required the deleted button, so a previously guaranteed solution ceased to be guaranteed. After eight counterexamples, program 287 remained.

> Check the actions and questions in the actual plan. Follow every possible reply through the last step. If no branch uses a deleted action, the answer is preserved.

The learner found this condition in a candidate space supplied by the developers. The developers also provided a [proof and limits of applicability](../tests/refine43/law/README.md). In use, the program still solves the joint deletion from scratch. If it predicted too many safe deletions, it tries them one at a time. Predicting too few merely misses an opportunity.

## First challenge to the old selector

In the [exhibition collection problem](../tests/practice43/confirm/confirm3/README.md), an attendant has 23 ticks. Each box takes two ticks to pack, and the buttons are numbered in reverse order. The solver finds that the attendant can collect the boxes on a fixed route regardless of which two sites have audio guides. Removing two queries leaves every action unchanged, right down to the last step.

| Problem as presented | Method 15 cost | Method 21 cost | Old choice |
|---|---:|---:|---:|
| All nine buttons | **9,502** | 51,164 | 15 |
| Same deadline, remove IDs 1 and 2 | **10,122** | 40,978 | 21 |

Method 15 first tries an easier problem with a known starting state. Method 21 builds a graph to compute the shortest time to the goal. Both found the same complete plan. Removing buttons changed the search costs, but method 15 remained cheaper in both rows. Switching methods added 30,856 units on the edited problem.

The following `explore` program works with other action models of the same format. It reads a validated version 93 memory from standard input and leaves the author's model and public arguments unchanged.

```sh
(
  set -eu
  d=$(mktemp -d)
  trap 'rm -r "$d"' EXIT
  sh tools/refine43/build.sh explore "$d/inspect" tests/practice43/confirm/confirm3/model.boy
  "$d/inspect" 2 23 reverse < evidence/refine43/study/parent.mem
)
```

The `box` record gives the original problem and the verified restrictions the program found. If the last two IDs in `pair` differ, that record identifies a specific edit that triggered a switch. Equal IDs mean the program found no switch in the range and is reporting its endpoints. The two columns of `before` and `edited` use the same order. Read the retention mask from left to right in original ID order, starting at zero. A 1 keeps the action. To disable prediction, put `--exact` before `explore`.

## Challenging the revised rule

Next, the program saw edits that preserved the answer and had access to 16 [candidate features](../tools/refine43/FEATURES.md) requiring a one-step probe. Its first decision now used the fraction of initial state and action pairs that were legal and affordable. With only the original problems, the same learner still checked the button count first.

To test the new rule, the program searched for two reduced versions with **the same button count and deadline**. It found the following pair for the [ten-minute delivery](../examples/action_ferry.boy).

| Remaining buttons | Usable state and action pairs | Actual plan | Selected method and cost | Alternative and cost |
|---|---:|---|---:|---:|
| Check the tide, use the depot | 4/4 | Go straight to the depot | 21 costs 28 | 15 costs 13 |
| Go to the east pier, use the depot | 3/4 | Go straight to the depot | 15 costs 11 | 21 costs 33 |

Each row also pays the same probe cost of four rule calls and four checks. The new rule made the more expensive choice in the first row.

Run the [challenge program](../tools/refine43/siblings.boy) to find this counterexample. The last two fields of `view` give the costs of the selected method and its alternative. The three subsequent rows starting with `94` record features, probe counts and 25 search costs for three presentations of the same problem. When passing a group to `fit.boy`, include every line from `box` through `end`, including the intervening `pair` record.

```sh
(
  set -eu
  d=$(mktemp -d)
  trap 'rm -r "$d"' EXIT
  sh tools/refine43/siblings.sh "$d/challenge" examples/action_ferry.boy
  "$d/challenge" 10 < evidence/refine43/probe/paired.mem
)
```

The program found 87 pairs with a clear winner among 622 old inputs. After retraining, it first checked how often a single step reached a previously unseen state. **Repeating the same 87 original exercises without edits also produced this first question.** This control suggests that a counterexample may be useful because it identifies exercises worth revisiting.

A later analysis drew 32 random samples with the same quotas per problem family. On the same test set, repeating the original exercises singled out by the program beat 28 random draws. Four random draws did better. The [results and limitations for all three rounds of new problems](../evidence/refine43/README.md) include the failures.

## Using the learned rule

The experimental entry point below uses the new selector only when explicitly given a version 94 memory. It chooses how to search from the rules and then verifies the plan as usual. The standalone generated program receives only the observations available at execution time. It has no access to the hidden initial state and needs no memory file.

```sh
(
  set -eu
  d=$(mktemp -d)
  trap 'rm -r "$d"' EXIT
  tool=tools/refine43/goodboy
  card=evidence/refine43/renew/new.mem
  "$tool" controller --memory "$card" "$d/live" examples/action_ferry.boy
  printf 'rising\n' | "$d/live" 9
  "$tool" plan --memory "$card" "$d/plan.boy" examples/action_ferry.boy -- 9
  build/goodboy release "$d/run" "$d/plan.boy"
  printf 'falling\n' | "$d/run"
)
```

With nine minutes the controller must check the tide, then go east on a rising tide and west on a falling tide. With ten minutes it can go straight to the depot. With eight it cannot guarantee delivery and returns status 3. If the search runs out of capacity, it retries with the original method. An unresolved search returns status 4. Missing input or an invalid reply returns status 2. Existing output files are never overwritten.

The experiment keeps the [action model's bounds](ACTION.md) of 1..64 initial worlds, 1..64 actions, a deadline of 0..64 and positive action durations. The standard `build/goodboy` command and previous memory formats remain unchanged.
