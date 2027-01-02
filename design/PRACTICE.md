# Learning how to search from prior problems

Goodboy can carry experience from one `.boy` program to another. The author still supplies only the [rules, observations and goal](ACTION.md). Experience helps the solver choose a search method. The solver must still establish the answer for the new problem.

## A two-minute example

Run the following from the root of the repository or an unpacked source distribution. You need only the local Goodboy toolchain and a shell.

```sh
make -s -j1 kit
sh tests/practice43/demo.sh
```

[Four exhibition displays](../tests/practice43/final/final2/model.boy) are wired incorrectly. The operator can swap adjacent connections or request a reading from the site. All 24 initial permutations are possible. The goal is to guarantee correct wiring within twelve ticks while asking as few questions as possible. A swap or a count of correct connections takes one tick. Reading the indicator panel takes four ticks, and a thumbnail preview takes seven.

The demo learns again from archived practice records. The display problem was absent from practice. One control uses the same method for every new problem, choosing the one with the lowest total cost on the practice set. Each row runs only its selected method.

| Experience | Selected method | Worst-case questions | State checks | Nodes expanded | Actual `step` calls |
|---|---|---:|---:|---:|---:|
| First 435 records | 5, bound the question count in each branch | 4 | 18,165 | 3,123 | 144 |
| Remove only nine slide exercises, leaving 544 records | 15 | 4 | 15,942 | 2,433 | 144 |
| Choose one fixed method from all 553 records | 15, try a subproblem with a known initial state first | 4 | 15,942 | 2,433 | 144 |
| Learn a selection rule from all 553 records | 21, precompute the shortest time from each individual state to the goal | 4 | 10,747 | 1,226 | 144 |

In both live replays, the controller first reads 0, swaps connections 1 and 2, swaps 2 and 3, then reads 1. It swaps 3 and 4 and requests the indicator panel. The replies `NNNN` and `NYNY` lead to different actions. Each replay asks three questions. The four in the table is the worst case over all starting permutations.

The [ribbon cutter](../tests/practice43/final/final4/model.boy) provides a counterexample. Five pieces require 15 units of ribbon in total. The rolls contain 8 and 11 units, so the operator must change rolls once. Five ticks of cutting plus two ticks to change rolls cannot fit in a deadline of six. Method 15 proves this in just 45 checks. The learned rule chooses method 21, which spends 1,010 checks building the graph first. Both return the correct answer. Across the full sets of sliding-stage and ribbon-cutter problems, the learned rule costs an estimated 1,283 and 6,918 units more than fixed method 15, respectively.

An irrelevant detail can change the selection. Add two permanently disabled buttons to the display problem and the resulting actions stay identical, but the learned rule switches to method 15. Reproduce this with `python3 -B tests/practice43/padding.py`.

## Challenge a learned rule

```sh
p=tests/practice43
m=evidence/practice43/final/course.mem
sh "$p/challenge.sh" "$m" "$p/final/final2/model.boy" 4 7 12 local
sh "$p/challenge.sh" "$m" "$p/final/final4/model.boy" 8 11 6 2
```

Replace the third path in each command with your own single-file rules, followed by their arguments. The [checker](../tests/practice43/challenge.boy) targets only the default format, version 93. It raises the action count from its current value to at most 64 to find the smallest number of permanently disabled actions that would change the selected method.

The new actions come last, so they cannot affect a feasible plan or a tie. In this version they affect only the second input to the selector. The checker can therefore perform the test without constructing a new problem or calling nonexistent actions.

When the selection changes, the checker **runs each method once on the original problem**, verifies the worst-case question count and reports the estimated costs. It leaves the memory file and normal controller execution unchanged. The display problem needs two extra actions to trigger a switch to a more expensive method. The ribbon cutter needs three to switch to a cheaper one. A switch establishes that this detail matters to the selector. An unchanged choice establishes only that the rule passed this particular test.

## Build your own practice set

```sh
(
  set -eu
  d=$(mktemp -d)
  trap 'rm -r "$d"' EXIT
  g=build/goodboy
  "$g" practice "$d/ferry" examples/action_ferry.boy
  for minutes in 7 8 9 10 11 12; do
    "$d/ferry" "$minutes" >> "$d/lessons"
  done
  "$g" remember < "$d/lessons" > "$d/guide.mem"
  "$g" controller --memory "$d/guide.mem" "$d/live" examples/action_ferry.boy
  printf 'falling\n' | "$d/live" 9
  "$g" plan --memory "$d/guide.mem" "$d/plan.boy" examples/action_ferry.boy -- 9
  printf 'rising\n' | "$g" run "$d/plan.boy"
)
```

You can compile a practice program for another set of rules, append its records to the same `lessons` file and rerun `remember`. Keep the raw records for further learning. The compact memory file cannot reconstruct the original measurements. The program does not automatically collect user input or train in the background.

- `practice OUT SPEC.boy...` generates a practice program. Each invocation performs 26 independent solves with the same rules and arguments, covering the original solver and 25 candidates. It emits one line of problem features and measured candidate costs. A proof that success cannot be guaranteed is also useful for learning. If every method exceeds its limits, the program exits with status 4 and emits no record.
- `practice --report OUT SPEC.boy...` generates a reporting program. It emits 26 lines of raw measurements, one per method. These lines are unsuitable as input to `remember`. A completed report exits with status 0. Per-method resource limits appear in the result column.
- `remember` reads 1 to 8,192 lines of the same format version from standard input. Each line may contain at most 320 bytes. Use nonnegative decimal integers of up to eight digits, separated by spaces or tabs. The default record contains 93, five features and 25 costs in method ID order, skipping reference method 20. Length is checked after the entire line is read. Output is 30 digits followed by a newline. It contains no task names, answers, action labels or executable source. Repeating an input increases its weight.
- `controller --memory FILE OUT SPEC.boy...` validates and embeds the memory at compile time. The controller selects a method at startup using the current arguments. `plan --memory FILE OUT.boy SPEC.boy... -- ARGS...` selects the method at generation time and delivers a standalone action program. Neither product needs to read the memory file again. Omitting `--memory FILE` selects the original algorithm.

## Reading the 30 digits

At each node, the [learner](../compiler/remember.boy) tries every threshold that separates the records for each feature. For each split it adds the costs of the cheapest methods on the two sides. Each side must have at least two records. The savings over using one fixed method must exceed a complexity penalty, set by default to 0.1 cost units per record. The procedure is greedy, recurses to a maximum depth of two, and keeps the first option encountered in a tie.

The first two digits identify the course version. Seven four-digit instructions follow in breadth-first order. In each instruction the first two digits identify the feature and the last two give a threshold. Values at or below the threshold go left. Feature 99 selects the method specified by the last two digits immediately. The entire file is validated, including branches that never execute.

Version 93 uses five features in order. They are the number of distinct initial states, the action count, the deadline, the number of initial states already at the goal, and the integer quotient `deadline / (distinct initial states + 1)`.

The [memory learned from 553 records](../evidence/practice43/final/course.mem) implements these rules.

| Conditions on the new problem | Method |
|---|---:|
| At most 7 actions, deadline at most 5 ticks | 15 |
| At most 7 actions, deadline over 5 ticks | 21 |
| More than 7 actions, at most 8 distinct initial states | 21 |
| More than 7 actions, more than 8 distinct initial states | 15 |

Practice selected the thresholds and method IDs. The methods themselves come from the [search implementation](../compiler/experience.boy). They share a caching scheme. Each solve starts with a fresh cache and nothing carries over between runs. When two sets of possible states are identical and all corresponding time budgets differ by the same offset, the solver can reuse the successor relations for an action. It still establishes the answer separately for each actual deadline.

| IDs | Method |
|---|---|
| 0–4 | Share transitions and solve for the original objective. |
| 5–9 | Once a good candidate exists, pass a strict upper bound on the number of questions to each subproblem. |
| 10–14 | Test whether zero questions suffice before running the full search. |
| 15–19 | First test the easier subproblem in which the unfinished state with the tightest time budget is known. |
| 20 | Original reference solver, excluded from the learned choices. |
| 21–25 | Enumerate reachable transitions for individual states, then compute shortest times backwards. Only a complete calculation can justify pruning. |

Each group of five uses the following orders for checking possible replies.

1. Original order.
2. Smallest minimum remaining time in the group first.
3. Largest minimum remaining time first.
4. Fewest scenarios before merging first.
5. Most scenarios before merging first.

The order changes which reply the solver examines first during proof. The operator still supplies the actual reply. The solver may prune only branches it can prove cannot beat the current candidate. Among actions with equal worst-case question counts, it still chooses the lowest ID. The order of reply branches in the generated source can differ.

## Accounting for work

The default `--report` columns, in order, are method, result, state checks, expansions, actual calls to `step`, allocated search nodes, budget consumed, scenarios considered in sorting, cached transition hits, graph seed checks, forward expansions, forward scans, forward rule calls, reverse expansions and reverse scans.

Results 0 through 64 give the minimum worst-case number of questions. Result 65 means the solver proved that no guarantee is possible. Result 66 means the search is inconclusive. Expansions include the forward and reverse graph nodes actually processed. Checks include transitions scanned in both passes. The last five columns break down work already counted in the earlier columns. Do not count it twice.

The default practice cost assigns one unit each to checks, expansions, rule calls, sorting checks, cache hits and graph seed checks. Running out of resources costs 10,000,001. The reference solver never enters the tree. This estimate is useful for analysis but does not measure elapsed time.

If the selected method reaches a search limit before emitting any actions, execution retries once with the original solver and fresh search storage. Each attempt has limits of 4,096 concrete states, 16,384 sets of possible states and 2,000,000 budget units. The worst case incurs the cost of both attempts. Status 3 means no guarantee is possible. Search status 4 means the outcome remains unknown. A separate status 4 occurs when `plan` has found a solution but the generated source exceeds 1 MiB. In that case it delivers no file and does not retry. Missing or unrecognized input during execution gives status 2.

To replay earlier experiments, `practice --size` retains the 20 candidates and per-problem relative cost of version 91. The `practice --behavior` option retains the 20 candidates, initial action probes and minimum-expansion objective of version 92. Both accept `--report` after the version option and emit 21 rows with the first nine columns. Do not mix records from different versions. Default version 93 needs no action probes before selection.

Run `make -s -j1 practice-test` to check both delivery modes, invalid input, impossible problems and retries after resource limits. The minimal demo, practice, learning and execution require no Python, network access or live model. Independent judges and batch reproduction use the Python standard library.
