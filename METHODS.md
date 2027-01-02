# Programming discovery methods

What must a program remember to answer a question it has yet to hear? Write the requirements once. Try different hypotheses about useful information, get counterexamples and compile the verified result. A hypothesis can fail without changing which answers are acceptable.

Run these examples from the project root. The finite examples use the native compiler. The symbolic front end for branching histories and the test suite require Python 3.11 or later. The resulting executables run independently.

```sh
make
gb=build/goodboy
$gb check --explain examples/rotations.boy
printf '0 0\n2 1\n' | $gb run examples/rotations.boy
make discovery-test
```

## A decision split across two places

In [rotations](examples/rotations.boy) a worker reports their previous shift. Tomorrow a coordinator learns an offset and must choose any day other than the rest day.

```text
early last_shift in 0..11
late offset in 0..2
answer day in 0..2
accept day != (last_shift + offset) % 3
```

The first program sees only `last_shift`. It sends **one of two symbols**. The second sees the symbol and `offset`. It cannot recover the exact rest day, yet it can always choose a working day. At offset zero, shifts 0, 1 and 2 allow {1,2}, {0,2} and {0,1}. Any pair can share a message. All three together cannot. This is why the compiler tests the intersection of *all* acceptable sets within each group.

```sh
$gb build build/send --sender examples/rotations.boy
$gb build build/receive --receiver examples/rotations.boy
code=$(echo 2 | build/send)
echo "$code 1" | build/receive
```

Both halves must be built from the same source and options. The combined program reads one whitespace-separated early and late tuple per line and prints the symbol and answer. `emit` writes standalone C11. Compiled programs contain only the tables they need. The compiler replays every legal pair against the original rules before emission.

### Source rules

Declare one or more `early` integers, optional `late` integers, then one `answer`. Inclusive endpoints are in 0..1000000. Use one declaration per line, ASCII identifiers up to 47 characters and `#` for comments. The current limits are 23 inputs, 128 early tuples, 4,096 late tuples, 65,536 pairs and 64 possible answers.

* `let name = expression` abbreviates a pure expression. Operators are unary `-` and `!`, then `* / %`, `+ -`, comparisons, equality, `&&` and `||` with C precedence. Integers are checked signed 64-bit. Division truncates toward zero. Logical operators short-circuit.
* `given` restricts legal inputs. It cannot depend on the answer. The caller must keep these promises. Executables check individual ranges only. At least one input must be legal.
* Every legal input must admit an answer satisfying all `accept` lines. At least one line is required. See [fare](examples/fare.boy) for a restricted domain.
* `guess cycle(k in 2..5) = last_shift % k` proposes sending a feature of the early inputs. Parameters are optional. Equal values share a symbol. The compiler checks each setting, reports conflicts with `--explain` and can fall back to search. `--using=cycle` requires this particular hypothesis. On rotations it needs three symbols. `--identity` sends twelve, and `--greedy` merges in input order.

The search minimizes symbol count. `--budget=N` limits attempted assignments to groups (default 50,000), excluding preprocessing and verification. When interrupted, a verified solution may have an unknown minimum. With `--limit=N` the compiler must fit the channel. Exit 2 means invalid input, 3 means inconsistency, a refuted requirement or a proven impossible limit, and 4 means inconclusive. A failed search never proves impossibility.

## Write a method in Goodboy

A finite specification fixes which answers are allowed. Its author need not choose how histories are grouped. A second programmer can replace the search entirely with a typed function. For example, save this deliberately wasteful method as `build/separate.boy`.

```text
fn propose(r: Relation) -> [u32] {
    let labels = new u32[r.rows];
    each i in r.rows { labels[i] = i; }
    return labels;
}
```

```sh
build/goodboy check --explain --method=build/separate.boy examples/rotations.boy
build/goodboy build build/shift --method=stdlib/methods/branch.boy --limit=2 examples/rotations.boy
printf '0 0\n2 1\n' | build/shift
```

`--method=FILE` explicitly compiles and runs a trusted program during compilation, including during `check`. The compiler provides [Relation](stdlib/methods/relation.boy) and the entry point. It passes no filenames or reference labels. Each `mask[i * cols + j]` is a signed 64-bit word whose set bits name acceptable answers. Bit zero corresponds to the lowest possible answer. Illegal input pairs accept every answer for the purposes of grouping. The proposal must return one label from zero through `rows - 1` per history. Label names need not be consecutive.

The compiler reconstructs possible answers from the original rules, intersects them across **every** history in each class, and replays the resulting decisions against all legal inputs. A method that writes to its own masks cannot weaken verification. A legal proposal proves feasibility. The verifier makes no general claim of optimality.

- [Voting](stdlib/methods/vote.boy) chooses answers, groups the histories that could use them, then discards the choices to see who else can join.
- [Branching](stdlib/methods/branch.boy) starts by trying to group everyone. When that fails, `shrink` isolates a conflict. The search prioritizes those histories and uses `snapshot` to explore alternatives without sharing changes across branches. Its node budget can leave a better solution undiscovered.

### Run a controlled experiment

```sh
sh tests/discovery/inquiry/build.sh build/study
build/goodboy observe examples/rotations.boy examples/fare.boy > build/study/cases
build/study/experiment < build/study/cases
build/study/compare < build/study/cases
build/study/experiment retest < build/study/cases > build/study/labels
build/goodboy check --labels=build/study/labels examples/rotations.boy
```

`observe` writes the row count, column count, answer count and row-major masks as decimal integers, one per line, for each source in order. `read_relation()` returns a zero-row sentinel at EOF. A saved proposal contains one decimal label per line, including a final newline. Use it only for the matching specification. The verifier repeats the same checks as for a live method.

[The experiment](tests/discovery/inquiry/experiment.boy) generates 100 exercises, tries candidate orderings and tests them on new input. A separate [subset solver](tests/discovery/inquiry/oracle.boy) finds the minimum for at most twelve rows. A zero in the minimum column means unknown. The [branch comparison](tests/discovery/inquiry/compare.boy) computes the same conflict twice and lets it affect priorities in just one run. These experiments need no Python interpreter.

### What transferred across problems?

Run `make inquiry` to compile the researcher, regenerate the exercises, and check the [paired results](tests/discovery/inquiry/expected.csv). To inspect each trial, use `sh tests/discovery/inquiry/draw.sh build/study`. All search, scoring, minimization and reporting in that command run in Goodboy. Shell commands build the programs and connect their input and output.

The [learner](tests/discovery/inquiry/learn.boy) duplicates rows in 60 problems. Duplication cannot change the optimum. It can change a vote. The learner counts losses and recoveries of optimality by support quartile, then tests both ordering directions on another 40 problems. Its four learned scores have exactly the same ordering as fixed increasing support. All four numbers can be discarded.

A [second experiment](tests/discovery/inquiry/synthesize.boy) constructs 56 ordering programs from seven set operations, four reductions and two directions. It selects the largest savings across the same 100 lessons. Program 38 ranks rows by how often they have no answer in common with another row in a column, largest first. Keeping only lessons 44 and 54 (zero-based) still selects it. Other subsets may also be sufficient. If all scores tie, `retest` shrinks the conflict and ranks histories by the clashes they would restore after one member is removed.

The methods were fixed in `d3c02a7` before inspecting the evaluation inputs. Two independent authors prepared [worn indexing rings](tests/discovery/inquiry/ash.boy) and [stroboscopic inspection](tests/discovery/inquiry/fern.boy). Each generator creates 100 problems. Both involve circular geometry, so the 200 inputs cover just two families.

| Method | Rings at minimum | Inspection at minimum |
|---|---:|---:|
| First fit | 46 | 81 |
| Voting with fallback | 70 | 91 |
| Second ordering, empty experience | 86 | 95 |
| Second ordering, increasing support | 89 | 95 |
| Second ordering, learned quartiles | 89 | 95 |
| Second ordering, synthesized program | 90 | 95 |
| Synthesized program with conflict retest | 90 | 96 |
| Bounded branch search | 100 | 100 |

All second-ordering methods keep the original answer if the alternative needs more symbols. Against code zero from the same rule generator with no lessons, retesting improved nine inputs and lost four. Against fixed increasing support it improved six and lost four. These comparisons equalize the number of attempts. CPU costs can vary. The learning cost and the cost of observing conflicts are additional. The branch solver uses a different search budget. None of these trials measures execution speed of the resulting applications.

### A conflict can help or hurt

Run `sh tests/discovery/inquiry/replay.sh build/replay` for two further sets of seven independently authored specifications. Their separate Python judges check the compiled binaries, replay the 1,169 legal inputs per method and compute minima. The six methods passed all checks. First fit reached eight minima, the native default reached thirteen, and voting, the learned quartiles and retesting each reached twelve. Branch search reached all fourteen.

In [overtones](tests/discovery/inquiry/second/overtones.boy), any two histories can share a message. Three can disagree. Native search used ten symbols with both 50,000 and one million assignment attempts. The independent minimum is nine. The branch solver found nine. Ignoring the conflict after computing it raised the count to ten. This comparison concerns solution quality. The counters in the two implementations measure different operations.

```sh
f=tests/discovery/inquiry/second/overtones.boy
build/goodboy check --explain --budget=1000000 "$f"
build/goodboy check --explain --method=stdlib/methods/branch.boy "$f"
```

A post-evaluation [renumbering test](tests/discovery/inquiry/renumber.boy) challenged the explanation. Prioritizing the conflict won one and lost five of 32 row permutations. It won all 32 column permutations, which leave the order of histories unchanged. Changing both produced one win and one loss. The identity of the first small conflict depends on traversal order. Keep this method optional.

The permutation test also exposed retained memory across otherwise independent trials. To measure it, run `sh tests/discovery/inquiry/draw.sh build/study` and then `/usr/bin/time -l build/study/compare < build/study/permuted.in` on macOS. Across 96 renumberings of the same instance the measured peak fell from about 168 MiB to 3.3 MiB on one machine. The paired output was byte-identical. [The region tests](tests/regions.py) exercise both temporary and intentionally retained state. Peak figures include process startup. The control used the compiler at `a45d3a8`.

## Synthesizing a search procedure

Run `make invent` to reconstruct two programs from small, finite experiments. Both generators are ordinary Goodboy sources. The first writes the search controller. The second writes a predicate for skipping alternatives. The compiler can use their combined output as a [method](#write-a-method-in-goodboy).

```sh
make
sh tests/discovery/invention/build.sh build/invention
cat build/invention/policy.boy
build/goodboy build build/answer --method=build/invention/method.boy --limit=2 examples/rotations.boy
printf '0 0\n2 1\n' | build/answer
```

### From final costs to control flow

The [interpreter](stdlib/methods/tape.boy) has one cell for each choice and an extra cell on the left. It can move left or right, increment or clear a cell, save a checked result and halt. It starts with zeroes. There is no automatic motion. Each observation selects a short sequence of instructions.

The [learner](stdlib/methods/induce.boy) tries programs in order of total length, from five to eight instructions. Each of five observations can use the same 156 words. A partial program runs until the first missing word. A fault, timeout or wrong final cost before that point discards every completion of that trace. The learner sees final costs and gets no demonstrations.

For [grouping](tests/discovery/invention/groups.boy), a cell contains a label. Labels can use at most one new number at each step. A sensor tests the current group's joint fit and whether the prefix can still improve on the saved group count. This is substantial prior knowledge. The [curriculum](tests/discovery/invention/induce.boy) enumerates all 2,800 one-column problems with one to four rows and three answer bits. A separate calculation counts the fewest bits hitting every row. Each failure adds one lesson. The [generated program](tests/discovery/invention/controller.boy) records all four revisions. The test regenerates it from scratch before comparing the two files.

| Observation | Through three rows | Through four rows |
| --- | --- | --- |
| Left boundary | H | H |
| Fits before the last row | R | R0 |
| Incompatible | + | + |
| Beyond the available choices | H | L+ |
| Fits at the last row | S | S |

With masks `6 5 2 1`, committing to the first feasible label yields `0012`. The new `L+` retreats one cell and increments it. The new `R0` clears a stale choice on the way forward. The controller first saves `0012`, then finds `0101`. Removing either left motion or clearing leaves no solution in the tested grammar and training budget.

Every partition has a unique labeling in order of first appearance. This controller visits each still-promising extension once. A failed intersection cannot recover by adding rows. Saving tightens the bound and causes the next observation to reject that leaf. The search is complete on reaching the left boundary. Through 12 rows, each prefix costs at most 13 dispatches, plus at most 12 extra observations after saving and one halt. Summing the counts of possible partitions for prefix lengths zero through eleven gives a bound below 12 million dispatches. On larger inputs the example method stops at 200,000 and may return a suboptimal feasible partition.

### Learning when to skip alternatives

The [second generator](tests/discovery/invention/invent.boy) asks when adding a row preserves **every** feasible subset of later companions in one column. It computes small labels by exhaustive subsets. A [counterexample loop](LANGUAGE.md#searching-with-counterexamples) tests 13,824 loop trees with different loop orders, bit domains, exit conditions and leaf truth tables. The final pass needs 90,625 predicate evaluations with replay and 947,351 without it. Both produce the same program.

* Program 331 passes all 296 one-row and empty continuations. With masks `7 14 5 3 8`, it permits keeping 7 and 14 together. Rows 5 and 3 fit separately but lose their only common bit. The search returns three groups instead of two.
* Program 6557 passes 14,800 three-bit cases. It asks for a single replacement for all lost bits. For old answers 15, incoming 5 and future rows 12 and 3, each lost bit has a replacement but no single bit serves both.
* Program 9515 passes 42,175 four-bit cases with up to two later rows. For **each** old answer there must be **some** retained answer present in **every** later row containing that old answer. The generated inner loop now scans rows. A second code generator evaluates possible replacements in parallel as a bit set.

For a fitting placement, any feasible subset of companions shares an old answer. Its replacement protects the entire subset. Conversely, taking all later rows containing one old answer proves that such a replacement is necessary in this column. Passing in every column suffices to move the current row from any alternative solution into the tried group. Removing it elsewhere can only relax the other group. This argument establishes safety for arbitrary mask widths. A proof timeout declines the cut. [Regression tests](tests/discovery/invention/proof.boy) include a case requiring all 63 future rows to expose one lost bit.

### Controls and transfer

The [scorecard](tests/discovery/invention/expected.csv) gives one row per family and arm. Each family contains 100 problems. Arm 0 is the existing handwritten branch method. Arm 1 is the early controller. Arm 2 is the final controller alone. Arms 3 through 5 add the three successively learned predicates. Arm 6 packs the final predicate. Arm 7 pays for that check but ignores its advice. Arm 8 only skips placements that leave every mask unchanged. Columns 32, 64 and 128 cap controller dispatches. They exclude the cost of observations. The [judge](tests/discovery/invention/score.boy) recomputes group intersections and compares with independent subset dynamic programming.

On the two development families the early controller reached the optimum on 127 of 200 tasks. Both the handwritten method and the final controller reached 200. The packed cut reduced dispatches from 42,169 to 33,284. Dispatches are not units of CPU time.

[Digit search](tests/discovery/invention/digits.boy) uses the same generated words and the same interpreter with a new sensor and scoring function. Find a positive multiple with as few nonzero digits as possible, within a fixed width. Direct enumeration of multiples confirms 6,193 optimal results and 18 infeasible cases. The controller improves on the first feasible result 631 times. It traverses the full digit tree. The application interface and the learner's instruction set both come from the experiment designer.

### Fresh problems and costs

The [frozen generators and scoring code](https://github.com/catoncat/goodboy/commit/9c04d3f058376dd436d7332c48c88d0d55055021) faced four more families of 100 problems. Separate authoring sessions received the table contract, size limits and guidance on problem variety. They had no solver access. The first three files stayed outside solver development. The fourth author started after the freeze. These are independent synthetic generators within the same project. They share the grouping objective. The exact judge and all policy decisions were fixed before evaluation.

| Family | Early | Backtracking | First cut | Final cut | Plain / final dispatches |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Archive panels](tests/discovery/invention/panels.boy) | 48 | 100 | 100 | 100 | 31,078 / 29,498 |
| [Phase banks](tests/discovery/invention/phase.boy) | 44 | 100 | 98 | 100 | 64,344 / 64,288 |
| [Factory tags](tests/discovery/invention/tags.boy) | 31 | 100 | 99 | 100 | 88,893 / 88,166 |
| [Island paging](tests/discovery/invention/paging.boy) | 10 | 100 | 97 | 100 | 63,586 / 63,586 |

The existing branch method also scores 400. On the last family the final predicate does 65,817 inner iterations without pruning anything. On all four families combined the packed version saves 0.95% of dispatches. At 64 dispatches it reaches 185 optima against 184 without the predicate. At 32 and 128 there is no gain.

[CPU measurements](tests/discovery/invention/cpu.csv) on arm64 macOS use 12 rotating rounds of 3,200 solves each. Median time per solve was 11.04 µs for the existing method, 12.64 µs for the induced controller alone, 20.10 µs with the final predicate and 18.61 µs with the packed version. Packing helps compared with the literal loop tree. The controller alone beats both. Measurements include allocations, observations and proof checks. They exclude compilation, training, input and the independent judge.

```sh
sh tests/discovery/invention/replay.sh build/invention
sh tests/discovery/invention/time.sh build/invention
```

The [18-row regression](tests/discovery/invention/proof.boy) makes a limit visible. Four mutually disjoint final masks force four groups and a checked labeling attains four. The learned controller still holds five after 12 million dispatches. The first two rows together use an answer that blocks all four final rows. Too many assignments to the intervening rows precede the split that would fix this.

### Compiling an induced controller

The [specializer](tests/discovery/invention/direct/specialize.boy) translates a five-word policy into a Goodboy procedure. It emits the instructions at observation sites and updates the prefix width only when crossing a cell to the right. The generated controller supplies its own moves. The specializer and the incremental width calculation are supplied by the library author. The interpreted version remains the reference for differential tests.

```sh
sh tests/discovery/invention/build.sh build/invention
build/goodboy build build/direct --method=build/invention/native.boy --limit=2 examples/rotations.boy
```

The [second CPU sample](tests/discovery/invention/direct/cpu.csv) adds two arms and rotates the eight arms over 16 rounds. Arm 9 executes the compiled controller and arm 10 also enables the packed cut. On the four already measured families, median CPU time per solve was 11.24 µs for the existing method, 12.66 µs for the interpreter, 9.52 µs for direct execution and 16.19 µs with the cut. The specializer was developed after the original evaluation. A run of `time.sh` now includes these two arms. The kernel measurement excludes the one-time cost to generate and compile a method.

### Checking the speed result

After the [specializer freeze](https://github.com/catoncat/goodboy/commit/fe9dc40c592e780b46631fe0037f0d3f555af564), four independent authors all produced problems involving a ring or a cycle. Three more were asked to avoid that structure and encouraged to include conflicts involving several rows. This deliberately changes the sample and cannot isolate the effect of cyclic structure alone. Each author worked in a separate session without the solver and supplied 100 synthetic cases. All seven families still ask for a minimum grouping. We kept the programs fixed across both samples.

| Sample | Early optima | Existing method | Compiled controller | Existing µs | Compiled µs |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Trains, diodes, detector, beacons](tests/discovery/invention/holdout/circular.csv) | 261 | 400/400 | 400/400 | 2.11 | 2.61 |
| [Buyers, voters, bylines](tests/discovery/invention/holdout/other.csv) | 168 | 300/300 | 300/300 | 14.11 | 4.75 |

The faster method changes with the sample. Each won all 16 rounds on its stronger sample. Times are medians of mean process CPU microseconds per solve, with eight solves per input and rotating method order (arms 0 and 9). They exclude synthesis, compilation and judging. The [checker](tests/discovery/invention/holdout/check.sh) compares [scores](tests/discovery/invention/holdout/expected.csv), checks group assignments and replays the compiled program against the interpreter and a separate exact solver. Run `make invent-extended` for correctness or keep the inputs for timing as follows.

```sh
sh tests/discovery/invention/replay.sh build/invention
sh tests/discovery/invention/holdout/check.sh build/invention
sh tests/discovery/invention/time.sh build/invention/holdout trains diodes detector beacons
sh tests/discovery/invention/time.sh build/invention/holdout buyers voters bylines
```

### Can the program also learn its sensor?

`make invent-extended` repeats the trials using a [learned sensor](tests/discovery/invention/sensor/invent.boy). Its teacher enumerates answer tuples and computes the fewest tuples covering every row. The learner receives only this price for each of 96 small tables. Every price lies strictly between one and the row count. The sensor experiment supplies its own exhaustive partition search. The controller generator subsequently uses only the inferred gates.

The sensor folds rows, then bits, then columns. Each fold learns an initial bit and an arbitrary two-input Boolean operation. Four of 32,768 candidates survive. All four retain either the still-available answers or their complement. A `shrink` pass reduces the 96 lessons to three that retain exactly these survivors. This does not identify what to measure outside the given family of folds.

The first solution starts every lane at one and takes AND with each input. It then folds lanes from one with `old & !input`, which flags an empty column. The same operation over columns accepts when none are empty. By induction this is exactly the original sensor at any legal width. In one column with at least two answer bits, every nonempty mask can arise after one row. Appending a singleton from the difference of two masks distinguishes them. A standalone exact streaming test therefore needs at least one bit per possible answer.

The [paired example](tests/discovery/invention/sensor/test.boy) has identical row sizes and pairwise overlap counts. In the first instance the last row can join only group zero in a two-group solution. In the other it can join only group one. The inferred sensor distinguishes them. Rebuilding the controller with these gates reproduces the same policy and all 600 per-case records. This is a replay on known cases.

### What did the failed branches cost?

Another [experiment](tests/discovery/invention/boxes/check.sh) learns how a failed placement constrains the choices at its parent. The inverse of a one-bit intersection is synthesized by truth tables and checked on all eight bit worlds. The supplied search tests whether a failure covers a different branch after exchanging group names.

On 1,250 new draws from five development families, attempts fell from 96,534 to 39,097. Work rose from 877,427 to 1,255,699 operations. This counts column probes, updates, restores and the cost of constructing and comparing failure bounds. It excludes first fit, bookkeeping and judgment. Run `sh tests/discovery/invention/boxes/check.sh` for the separate effects of propagation, early termination and group exchanges.

### Teaching a second machine

The [register experiment](tests/discovery/invention/registers/learn.boy) keeps the same program learner and replaces the tape with three registers. Starting with money, price and a zero counter, buy as much as possible. The next item costs one more than the last. Observations compare the registers with zero and each other. A program may swap, subtract, increment and halt. Training supplies only final balances and counts for 64 pairs.

The first learned program contains the word `AYZ`. It pays the current price, raises the price and increments the count. Now make prices rise by two. The experiment adds every learned multi-instruction word to the vocabulary, starts again with an empty controller and charges the primitive instructions inside every word. The learner uses `AYZ` followed by `Y`. The expanded program runs without the earlier vocabulary. Both stages pass all 65,472 other pairs with initial values from 1 to 256.

| Search for the second rule | Primitive attempts | Result |
| --- | ---: | --- |
| Empty library, three letters per observation, eight total | 634,005,666 | Exhausted |
| Empty library, four per observation, nine total | 1,587,759,034 | Solved |
| Earlier words, three tokens per observation, eight total | 547,586 | Solved |
| Reverse each earlier word | 18,743,004 | Solved |
| Delete only `AYZ` | 2,417,082,806 | Exhausted |
| Try repeating one operation in the first program | 558 | Solved |

Learning the first program costs 71,206,026 primitive attempts. Including that work, the expanded vocabulary uses about 22 times fewer attempts than longer flat search. The token grammar changes which programs fit. These counts exclude interpreter overhead. This is a close transfer test with a deliberately simple competing edit. Repeating just one instruction wins by a large margin here. The edit rule itself came from the experiment designer.

```sh
sh tests/discovery/invention/registers/check.sh
sh tests/discovery/invention/registers/check.sh full
```

## Learning the actions and the meaning of a cell

The seven-instruction controller could move before writing. What if each action can only write the **old** cell? The [machine](tests/discovery/equations/field.boy) has no movement instructions. Each observation selects simultaneous changes to the cursor `h` and the current value `x`. Each change has the form `a + b*h + c*x` with coefficients from −1 through 1. The same grammar can change how a previous cell is read. The current cell is read literally.

The experiment supplies the five observations, compatibility check, checked output port, stop on a stationary unpublished step, 96 training steps per trial and a budget of seven nonzero coefficients or publish flags. There are 27 possible readouts and 1,458 updates per observation. The [learner](tests/discovery/equations/learn.boy) receives no optimal costs, demonstration paths or previous controller. Each of 2,800 small inputs starts with the singleton cost. A cheaper checked result lowers the target for all orderings of those rows.

The first controller needs two groups for `4 6 3 1` and three for `6 3 4 1`. Sharing the cost forces it to reconsider its own decisions. Five failures lead to [these equations](tests/discovery/equations/frozen.boy).

| Observation | New position | Write at old position | Publish |
| --- | --- | --- | --- |
| Boundary | h | x | No |
| Fits, more rows | h + 1 | x + 1 | No |
| Conflict | h | x + 1 | No |
| Out of range | h − 1 | 0 | No |
| Fits, last row | h | x | Yes |

The learned readout subtracts one behind the cursor. Advancing stores the next choice in the cell. Looking back still reveals the chosen label. Returning to that cell makes the next choice immediately available. Clearing the abandoned child prepares it for its next visit. This gives the same search order as the original controller with different writes.

On [Ash and Fern](tests/discovery/equations/expected.csv), isolated costs reach 127 optima in 200 problems. Shared costs reach 200, with the same 42,169 dispatches as the previous controller. Discovery examined 5,034,252 partial tables and executed 62,001,446 steps before a separate census. Fixing the readout or changing only one coordinate per step exhausts this grammar and budget. The [judge](tests/discovery/equations/judge.boy) compares completed and interrupted runs, recomputes every group and checks the minimum independently. Equal dispatch counts do not imply equal time.

```sh
sh tests/discovery/equations/check.sh
sh tests/discovery/equations/run.sh tests/discovery/inquiry/ash.boy
```

### Learning where to read and write

The need for a changed readout depends on the write restriction. A [second learner](tests/discovery/equations/address/learn.boy) keeps literal labels and searches for two address expressions. The move is zero or one signed term from 1, the head position h and the current value x. The write and read offsets can each add up to two signed terms from 1, h, x and the chosen displacement d. An update may now use a different cell as its operand. The same grouping sensor and checked output remain.

The [first minimum fit](tests/discovery/equations/address/frozen.boy) writes at h + d and reads at h + 1 when a cell operand is needed. Advancing clears the cell being entered by subtracting its own value. Retreating increments the parent in the same step. These uses explain why a second fit reading at h + d works too. Fixing either address to h failed within the eight-term budget. These bounds apply to different machines, so the weights cannot be compared as running costs.

Six programs tied on the six accumulated failures. The first was selected by enumeration order. Replaying the learner's own 2,800 cost records subsequently exposed six misses for each of the last four programs. The [independent judge](tests/discovery/equations/address/expected.csv) gives the six fits 600, 600, 446, 446, 378 and 378 optima on the same 600 test inputs. No exact judge is linked during synthesis. Run `sh tests/discovery/equations/address/check.sh` to repeat the search.

### When can a result teach another ordering?

The [first experiment](https://github.com/catoncat/goodboy/commit/075d16df03033a729900e2a449c453ef27022227) assumed a permutation preserves the cost. The current trainer instead asks which adjacent exchanges preserve every feasible grouping. It learns the effect of a sequence on one group, then tests whether two effects commute. If two adjacent jobs go to different groups, their local sequences stay unchanged. If they go to the same group, the test covers every earlier and later job in that group. These are sufficient conditions. The experiment designer supplied the proposal to try swaps.

In the [workshop](tests/discovery/equations/workshop.boy), the reader keeps the current common answers and the last ticket. Only the existence of a common answer matters. [Learning the effects](stdlib/methods/algebra.boy) gives 8 states, 8 actions and 21 interchangeable pairs. The 2,800 inputs now share 329 accounts. Asking the reader to preserve the last ticket as well blocks every nontrivial exchange. That control reproduces the isolated controller byte for byte. The automatically shared accounts reconstruct the original winning equations exactly.

On [arts grants](tests/discovery/equations/grants.boy) and [show transfers](tests/discovery/equations/shows.boy) the frozen shared controller reached 200/200 optima. The isolated one reached 106. Independent sessions supplied these synthetic tasks after the equations were frozen. The experiment replacing the hand-supplied grouping key reused those tasks as regressions.

An [order-sensitive control](tests/discovery/equations/contrast.boy) forbids B immediately after A, allows C to interrupt the pair and ignores D. From a fresh start BC and CB end in the same state. ABC needs two groups while ACB fits one. On all 256 length-four inputs, sharing all orderings gives 56 impossible targets. Checking only from reset gives 11. Checking contextual equality gives zero, retaining 121 accounts. See [the measurements](tests/discovery/equations/exchanges.csv) in order of increasing checks. In the workshop rows, control 1 preserves the audit ticket.

### Deriving an operation on fragments

A sequential state tells what to do next. A fragment placed after another fragment must also say how it acts on its **left** context. The [library](stdlib/methods/algebra.boy) takes a finite deterministic reader with a reset state, output vector and row-major transition table. It returns codes for single symbols, a binary multiplication table for joining arbitrary fragments, and the output for each code. Code zero represents the empty fragment. The product is the syntactic monoid of the reader's observation function.

1. [Distinguish states](LANGUAGE.md#which-differences-can-matter-later) by every future observation. Start with a single probe at reset.
2. Enumerate words in order of length, retaining one representative for each vector of outcomes on the probes. Append each letter to every representative.
3. Check those same equalities one letter to the left. A failed equality supplies two words and a new starting state that tells them apart. Add this probe and rebuild the representation.
4. At closure, compose representatives to generate the multiplication table. A capacity failure returns no law.

Why is one letter enough? For each successor of a probe, the checks establish by induction that every word has the same effect there as its representative. Equality on probes therefore survives prepending any letter, hence any prefix. Appending letters is already well defined by deterministic transitions. Conversely, two different codes disagree at some reachable probe. A prefix reaches it and a suffix exposes the difference. Every exact composable representation must separate the two codes.

The [independent audit](tests/discovery/algebra/audit.boy) uses the original transitions. Of 5,832 three-state binary readers, 2,580 needed more codes than the sequential reader. A six-state example increments up to five and lights a lamp there. A second button does nothing. Making it move only state three back to two leaves the six sequential states intact but changes the required fragment vocabulary from 6 to 31.

The [fixed-cap experiment](tests/discovery/algebra/expected.csv) used four independent sets of 24 readers. The first two both involved inspection belts. Two further authors were asked to avoid windows and counters. With room for 256 codes, 62 readers produced verified products. The other 34 exhausted capacity, 16 on robot struts and 18 on optical switches. Zero actions in this file indicates exhaustion. The representation can grow much faster than the state count. The explicit multiplication table alone uses the square of the vocabulary size.

```sh
sh tests/discovery/algebra/check.sh
```

## What does a subtree need to remember?

Write a function `price(t:Net) -> int` that scores a small tree by any method. The [example](tests/discovery/trees/airtime.boy) tries every subset of transmitters. It reports the maximum revenue under a rule that neighbors cannot both transmit. The learner can ask for prices. It never sees a winning subset. Try a different function by passing its path to the same script.

```sh
make
sh tests/discovery/trees/try.sh tests/discovery/trees/airtime.boy
make derive
```

Each [tree](stdlib/methods/trees/net.boy) has one bid per site and one fee per incoming link. Site zero is the root. The two constructors create a single site and connect two roots, keeping the left root. A representation must compute **all** its fields on both constructors. A field that separates every example can still fail this test.

The [search](stdlib/methods/trees/expand.boy) starts with the price alone. It tries substituting two trees with equal fields into the same context. A disagreement supplies an experiment. Reuse the partner tree and fee, optionally replacing one bid or fee with the input price. Measure the increase over substituting a blank site. Rank the new fields by the number of conflicts they resolve. Reconsider the choice if an extra field creates an unresolved conflict or if [formula synthesis](stdlib/methods/trees/compose.boy) fails.

The library supplies 28 small trees, 3,136 ordered joins, the measurement grammar and the traversal. Expressions take the maximum or minimum of at most eight sums, each containing at most three inputs or constants. Search tries up to five fields and visits at most 16 candidate representations. These choices bound what it can discover. Passing the examples alone offers no general correctness guarantee.

### A failure that changes the representation

Require at least three links between selected transmitters. [All 19 original measurements together](tests/discovery/trees/joint.boy) confuse two sites with bids (3,1) and fee 0 with sites (3,0) and fee 1. Both earn 3. Joining the same partner makes them earn 4 and 3. Of 87 conflicting pairs, the first new measurement resolves 72 but leads to a dead end. The learner retreats to one resolving 70, then finds a second field that resolves the remaining 17.

The [generated actions](tests/discovery/trees/actions.boy) have a direct interpretation. Write A for the best price, B for the best when the root is excluded, and C for the best when both the root and its children are excluded. Offer an extra bid of A two links away, with a zero bid in between. Accepting the offer excludes only the old root. The blank comparison subtracts A, leaving B. Offering A one link away gives C. These auxiliary meanings were inferred after inspecting the generated code.

For a left tree L and a right tree R, sites at depths i and j are i + 1 + j links apart. A valid selection either excludes both roots or excludes the first two levels on one side. Thus the new A is the largest of B(L)+B(R), A(L)+C(R) and C(L)+A(R). For B omit the middle choice. For C take C(L)+B(R). Single sites start at (bid,0,0). This proves the three generated updates by induction for nonnegative bids without overflow.

For ordinary nonadjacent sites the two-field update compares keeping either root silent. For matching links it compares skipping the new edge with taking it and leaving both endpoints previously unmatched. In both cases B becomes B(L)+A(R). The [standalone program](tests/discovery/trees/solve.boy) accepts at most 100,000 sites, with bids and fees up to one billion. The learned fold takes one step per site and one per link. The exhaustive price function and search engine are absent from that build.

### Independent checks and limits

[Two seeds](tests/discovery/trees/verify.boy) give 512 exact prices per rule on 7–14 sites. Removing one extra field at a time on the three-link rule introduces 384 or 244 errors in 512 trials. A [separate checker](tests/discovery/trees/stress.boy) compares 4,032 prices across 1,344 trees against subset enumeration. The three rules were known during development. The standalone example below reads the rule, site count, then parent, bid and incoming fee for each site. It prints 7.

```sh
lib=stdlib/methods/trees
src=tests/discovery/trees
build/goodboy release build/trees "$lib/net.boy" "$lib/basis.boy" "$lib/fold.boy" "$src/actions.boy" "$src/solve.boy"
printf '2\n3\n0\n7\n0\n0\n6\n10\n0\n4\n15\n' | build/trees
```

Three independent authors then supplied [festival](tests/discovery/trees/festival.boy), [ferries](tests/discovery/trees/ferries.boy) and [trails](tests/discovery/trees/trails.boy). The last two express the same objective. Each chosen edge now costs a fee. A site pays only at a particular selected degree. The frozen learner fails to find a closed representation for all three specifications. The check keeps these failures distinct from emitting an incorrect program.

### What can a change in price reveal?

Run `sh tests/discovery/trees/edges/check.sh`. This second experiment uses those three failures as development cases. The [probe](tests/discovery/trees/edges/probe.boy) changes each bid and fee by one unit in both directions. It keeps observations where the two differences agree and the resulting linear expression reproduces the price. Each distinct fee response becomes a letter that acts at both ends of a link. Can the letters around a site predict its bid response?

The [learner](tests/discovery/trees/edges/learn.boy) tests whether to distinguish the two ends and which letters it can erase. It chooses the smallest consistent set of words. The most frequent output among distinct words becomes the default. Prefixes of exceptions become states. The [generated program](tests/discovery/trees/edges/festival_model.boy) supplies the transitions and payouts. The measurement scheme, four-letter limit, default rule and [maximizing traversal](tests/discovery/trees/edges/fold.boy) are fixed by the experiment.

After 300 probes and 180 checks on trees of up to six sites, each program matched all 256 larger prices on 7–14 sites. Disabling erasure gave 129, 224 and 224 correct prices respectively. The last two runs repeat one objective. A [rival](tests/discovery/trees/edges/rival.boy) with a different default also matches all 480 small festival prices. On a seven-site tree with unit bids, free links and parent list `0 1 1 3 2 0`, it predicts 4. Both the generated program and exhaustive enumeration give 3.

Two new specifications, [parking](tests/discovery/trees/edges/parking.boy) and [studios](tests/discovery/trees/edges/studios.boy), both defeat the frozen learner. It rejects conflicting observations before emitting code. The [smallest pair](tests/discovery/trees/edges/ambiguity.boy) connects bids 6 and 2 with fee 1. Swapping the bids leaves the price and fee response unchanged. Raising the root bid by one increases only the first price. A local word containing only the fee response cannot identify which end won.

## Carry a conjecture into another program

```sh
$gb derive --explain examples/fare.boy > build/idea.boy
cat build/idea.boy
$gb check --explain --ideas=build/idea.boy --using=learned tests/discovery/fresh/loading_bay.boy
```

The compiler generates `guess learned(k in 2..12) = (@0 / k)`. The positional input `@0` lets a rule about ticket zones compete on a loading dock. The new program needs three symbols, using divisor two instead of three. An idea file can propose guesses or refinement rules. It has no authority to change the specification. The expression search accepts guesses only.

`derive` first finds a feasible channel size. It then seeks an expression meeting that size, independently of the table's symbol numbering. The bounded grammar combines early inputs, constants 0 through 12, arithmetic, `<` and `==` in at most seven nodes. Equal value vectors share an entry. A rejected merge supplies a set of histories that every future candidate must separate. Turning off this feedback takes full checks from 6 to 82 on rotations and from 6 to 38 on fare. These counts exclude the cost of constructing and screening expressions.

### What transferred?

The [first four](tests/discovery/authored/transfer.csv) and [next eight](tests/discovery/fresh/transfer.csv) programs came from separate authoring sessions given the language contract. These are internal tests. Their judges check the executables on all 703 legal pairs. The first judge also computes the optimum by covering inputs with receiver functions. The partition tests compare 10,000 small random relations with subset enumeration.

The trial compares empty memory with the two declarations derived from rotations and fare. Each imported setting costs one proposal. At 64 proposals both versions find a compact expression for 3 of 12 tasks. At 14,000 both find 6. On the loading dock, proposals fall from 34 to 12 but full checks rise from 4 to 12. On charging, proposals rise from 14 to 36. The extra hypotheses do not increase coverage. All twelve table implementations still work. Run `make discovery-test` to rebuild, check the binaries, reparse successful guesses and reproduce both CSV files in memory.

A [further six cases](tests/discovery/harbor/transfer.csv) add 949 legal pairs with independently computed minima. Both variants find zero expressions at 64 proposals and three at 14,000. All six table implementations meet the independent minima.

### Change the question a conflict triggers

A conflict can be the input to another program. [split.boy](stdlib/methods/split.boy) defines three questions and competes three ways of using them. Try a new question here without editing the C compiler.

```text
refine point(t in clash, a in answer) = can(t, a)
refine uniform(a in answer) = all(t in clash, can(t, a))
refine absent(a in answer) = all(t in clash, !can(t, a))
try point
try uniform, point
try absent, uniform, point
```

A trial starts with one group. Its `clash` lists hypothetical future inputs for which no reply suits the whole group. For each early input, `can(t,a)` tests whether reply `a` is acceptable at that hypothetical input, counting excluded pairs as unconstrained. No actual future input is visible. Try questions in order with ascending parameters. The first question whose answers differ splits the group. Repeat on each side. Every complete plan is independently checked.

```sh
build/goodboy check --explain --refine --ideas=stdlib/methods/split.boy examples/relays.boy
```

| Program | Point first | Uniform first | Absent first | Proven minimum |
| --- | ---: | ---: | ---: | ---: |
| [Rooms](examples/rooms.boy) | 7 | 2 | 2 | 2 |
| [Labs](examples/labs.boy) | 2 | 3 | 3 | 2 |
| [Relays](examples/relays.boy) | 44 | 23 | 8 | 8 |
| [Ferry](tests/discovery/harbor/LanternFerry.boy) | 7 | 7 | 7 | 3 |

The outcome depends on the questions. `--refine` isolates these trials and keeps the smallest verified result. Its work counter counts questions across trials. Each trial permits two million expression visits. Without this flag the ordinary search also competes and can prove minimality. The ferry exposes the cost of an irreversible early split.

## Program the experiment

The second question is how to discover a state update when the specification describes exponentially many possibilities. Here is the complete problem in [compass](tests/discovery/compass/compass.boy).

```text
start x=1, y=0
H: x, y | 0-x, 0-y
Q: 0-y, x | y, 0-x
S: x+1, y | x-1, y | x, y+1 | x, y-1
read (x*x+y*y)*(x*x+y*y)
```

Start in one world. Each letter replaces every world by all of its alternatives, counting duplicates. Comma-separated updates are simultaneous, in declaration order. Sum the final readout over all worlds. Inputs are words. A rule uses a single ASCII letter. Expressions are integer polynomials in the starting variables using addition, subtraction and multiplication.

The compiler can discover a fixed set of registers, their initial values, a simultaneous linear update per letter and a readout. Each register sums a polynomial over the worlds. A second Goodboy source file controls how to invent these polynomials. For example, [reconsider](stdlib/methods/reconsider.boy) tests which old questions deserve a second life.

```text
vary memory = prior
prefer = registers divisions terms borrowed
seed = memory + answer
holes = bank | pull | residual
offers = holes | origin + holes
grow = offers | cheap | first
```

* A binding names a list of questions. `+` concatenates lists. `|` applies transformations from left to right. A `probe name = polynomial` supplies a specific question.
* `answer` is the readout, `unit` counts worlds, `empty` proposes nothing and `prior` contains the seed questions from an earlier method. The compiler starts with `seed` and reevaluates `grow` as the independent questions in `bank` change.
* `pull` asks what a question will read after each possible next letter, expressed in today's variables. `residual` subtracts everything already explained by the bank using exact rational arithmetic. A failed equation thus supplies a candidate for the next register.
* `origin` extracts the constant term. `atoms` splits a polynomial into monomials. `cheap` orders by term count, then variable occurrences. `first` keeps one item. Transformations drop zero questions.
* `vary` compares no questions, all questions, each single deletion and each question alone, with duplicates of the same index set removed. Supply up to 16 prior questions or explicit probes. `prefer` minimizes the listed costs in order. They measure register count, rows with an exact division, nonzero matrix entries including readout, and imported questions. The first trial wins ties. Omitting both lines runs one experiment.

### Changing the rules

```sh
gb=build/goodboy
dir=tests/discovery/compass
$gb derive "$dir/compass.boy" > build/old.boy
$gb check --ideas=build/old.boy "$dir/longsouth.boy"  # expect exit 3
$gb run --explain --prior=build/old.boy --ideas=stdlib/methods/reconsider.boy "$dir/longsouth.boy" -- HS QS
```

The [changed rule](tests/discovery/compass/longsouth.boy) doubles the length of the south step. Previously, H and Q agreed on all three registers. After S, they now score **90 and 114**. Reusing the old registers as a complete solution fails. Using them as a starting point lets the method keep just `x*x + y*y` from the old list. The new solution needs six registers. Deleting that one suggestion raises the number of divided rows from zero to four. The new method uses 31 nonzero coefficients in place of 30. Reversing the change, keeping every suggestion wastes three registers. The same method drops them all.

The compiler checks that the readout and every one-step update are identities in the proposed registers. Initialization plus induction then covers every input word. If closure fails, a concrete reachable collision is a refutation (exit 3). Failure to prove an identity alone is inconclusive (exit 4). For example, a variable initialized to zero and only doubled stays zero, even if the general polynomial calculation treats it as unknown.

The symbolic front end uses only the Python standard library at compile time. Both front ends emit standalone C11. The native word evaluator accepts words of up to 4,096 letters as separate arguments, including the empty word. It uses signed multiple-precision integers. Compilation has expansion limits, at most 64 registers, 63-bit initial magnitudes and 31-bit row divisors and scaled coefficient magnitudes. The finite front end is written in C and has no Python dependency.

### Checking the result

[Tests](tests/discovery/series_cases.py) use independent computations on 511 words each for drift and garland, 3,280 each for the compass variants and 5,554 each for the jig variants. For each problem the tests also find an invertible matrix of answers on prefix and suffix pairs. A linear machine with fewer registers could not produce that matrix. The bounds below apply only to rational linear updates and readout, counting a constant coordinate if one is needed.

| Problem | Separate monomials | Default method | Linear lower bound |
| --- | ---: | ---: | ---: |
| [Drift](examples/drift.boy) | 11 | 4 | 4 |
| [Garland](examples/garland.boy) | 3 | 3 | 3 |
| [Compass](tests/discovery/compass/compass.boy) | 6 | 3 | 3 |
| [Long south step](tests/discovery/compass/longsouth.boy) | 9 | 6 | 6 |
| [Positioning jig](tests/discovery/jig/jig.boy) | 3 | 3 | 3 |
| [Retrofitted jig](tests/discovery/jig/retrofit.boy) | 5 | 5 | 5 |

These are development examples. The method for comparing subsets was designed after seeing the reverse transfer failure. Search, compilation and execution have distinct costs. Run `python3 -B tests/discovery/cost.py build/goodboy` to measure both directions locally. It includes process startup, uses one build per variant and reports six-run medians for checking and executing four 1,536-letter words. The structural preference is a heuristic for cost, with no runtime guarantee.

## A transfer test on a different problem

A separate author supplied a [two-merchant ledger](tests/discovery/ledger/judge.py) and an independent judge after the comparison method was fixed. This is one internal transfer test. The [old rule](tests/discovery/ledger/before.boy) pools posted balances. The [new rule](tests/discovery/ledger/after.boy) evaluates the two balances separately. Swapping posted balances before settlement used to be invisible. The old summary gives 17 for both `S` and `XS`. The new answers are 99 and 33.

```sh
gb=build/goodboy
$gb derive tests/discovery/ledger/before.boy > build/ledger.boy
$gb derive --explain --prior=build/ledger.boy --ideas=stdlib/methods/reconsider.boy tests/discovery/ledger/after.boy > build/revised.boy
$gb run --ideas=build/revised.boy tests/discovery/ledger/after.boy -- S XS
python3 -B tests/discovery/ledger/compare.py "$gb"
```

| Starting questions | Registers | Divided rows | Nonzero coefficients |
| --- | ---: | ---: | ---: |
| None | 15 | 7 | 154 |
| All six | 19 | 16 | 210 |
| Selected by the method | 15 | 5 | 152 |
| Selection with the useful question removed | 15 | 7 | 154 |

Of 14 trials, the winner borrowed only the sum of posted and pending balances across all histories. The compiler had generated that question as `probe r5 = a + p + b + q`. In the reverse direction, the winner borrowed nothing. The judge traces each balance backwards through the journal and checks 1,381 words per version. The cost script also times a separate build from the saved questions, which repeats the proof without the subset search. The first run used an earlier diagnostic and pretty-printer implementation. The checked-in compiler reproduced the same choices and counts.

In two local arm64 macOS runs, building with subset selection took 1.19 and 1.23 seconds, compared with 136 and 138 ms from scratch. Rechecking the saved 968-byte proposal and building took 105 and 109 ms. Execution on four 1,536-letter words changed from 10.39 to 10.05 ms in one run and from 11.21 to 11.47 ms in the other (ten-run medians including process startup). The smaller arithmetic description did not yield a consistent execution speedup.
