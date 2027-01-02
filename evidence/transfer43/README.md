# Transfer of counterexample ordering to navigation

The frozen Goodboy program solved **83 of 125** external cave instances without experience and **99** with experience. Randomly relabeling cells reduced the mean gain from 16 to about three. The first ten practice tasks produced the same test results as all 100.

[Replay](replay.html) · [Protocol](protocol.md) · [Predictions](predictions.csv) · [Search traces and failures](trace.txt)

## What transfers?

Given a map but no current position, choose one fixed sequence of left, right and down moves. A wall blocks movement. The sequence must take every individually reachable start to the same cave without feedback.

For cave 3 on small map 9, all 16 starts can reach the target. The untrained policy takes starts in cell order. Its shortest route from the upper left took nine moves and served only seven starts. Adding counterexamples forced the solver to handle six starts simultaneously.

The learned policy prioritizes positions that few moves change. After checking the target itself, the first unsatisfied start was the upper right, blocked on the right and below. It needs at least 14 moves. Its shortest path, left five, down three, right four, down two, also serves all 16 starts according to the independent judge. The single-start lower bound proves optimality for the whole group.

| Experience | Served by first nonempty route | 50,000 reads | Reads with relaxed limit |
| --- | ---: | --- | ---: |
| None | 7 / 16 | Unresolved | 135,289 |
| 100 tasks | 16 / 16 | Passed | 335 |

The 335 reads include 57 to inspect transitions, 54 for single-start search and 16 × 14 for verification. Reads quantify work rather than elapsed time. An [independent reconstruction](../../tests/transfer43/trace.py) checks outcomes, attempts, reads and rounds from the map. The replay shows every start while the solver can stop verification at the first failure.

This example was selected afterward. The first cave in file order has just one start, already at the goal. Both policies choose no moves. The untrained one spends zero reads and the trained one 27. The original internal task 101 remains relay C1.

## External data and scope

Maps and cases come from [Google Code Jam 2012 Round 2](https://github.com/google/coding-competitions-archive/tree/87385db7dbd81b281225412b8ad496334536d016/codejam/2012/round_2/descending_in_the_dark). See [data and license](../../tests/transfer43/google/README.md). The external problem was selected after solver freeze. [Coverage and scoring](protocol.md) were fixed before retrieving inputs. Predictions preceded official answers. SHA-256 of `predictions.csv` is `fd60d6063510e06338217b369f09153e5e14f04050a528abc8bc21105ec4d8bb`.

During practice the program tries several counterexample orders and accumulates their losses. Each test runs in a fresh process with transition tables, the same budget and one ordering code. Both versions can revise hypotheses within a task. Tests never update memory. Training and inference run offline without neural networks or converted weights.

The [adapter](../../tests/transfer43/transfer.py) supplies complete transition tables and computes individually reachable starts, solving part of the original task. It supplies no common route. The solver sees no map, coordinates, names or official answers. The [independent judge](../../tests/transfer43/cavecheck.py) computes reachable starts by reverse search, checks official counts and feasibility, replays positive answers from every start and searches sets of possible positions for shortest length and tie order. Negative answers must match the official result. Budget exhaustion earns no credit.

Of 261 caves on 40 maps, the frozen interface accepts maps with 2–64 passable cells. This covers 125 of 126 small cases on 19 maps and none of 135 large cases. Across both sets, 134 caves are on oversized maps and two on single-cell maps. [Coverage](coverage.csv) includes every case regardless of score. Caves share maps.

## Paired evaluation

| Reads per task | Practice tasks | Correct / eligible | Correct infeasibility proofs | Unknown | Batch reads | Median batch time |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
|---:|---:|---:|---:|---:|---:|---:|
| 50,000 | 0 | 83 / 125 | 14 | 42 | 1,834,693 | 8.63 ms |
| 50,000 | 10 | 99 / 125 | 19 | 26 | 729,281 | 5.79 ms |
| 50,000 | 50 | 99 / 125 | 19 | 26 | 729,281 | 5.76 ms |
| 50,000 | 100 | 99 / 125 | 19 | 26 | 729,281 | 5.55 ms |
| 2,000,000 | 0 | 98 / 125 | 14 | 27 | 15,744,835 | 60.38 ms |
| 2,000,000 | 10 | 104 / 125 | 19 | 21 | 3,611,263 | 15.57 ms |
| 2,000,000 | 50 | 104 / 125 | 19 | 21 | 3,611,263 | 15.30 ms |

Neither version gave a wrong answer under the original numbering. At 50,000 reads the trained policy added 11 routes and five infeasibility proofs across six maps, losing none. Among 83 common successes, reads fell for 32 and rose for 51. A few expensive tasks drove the aggregate reduction from 259,180 to 67,589. At two million reads, the gain was six with no losses. Of the [21 remaining cases](unresolved.csv), 17 are infeasible and four require 17, 18, 21 or 23 moves, exceeding the 16-move limit.

Seven interleaved runs on one Apple Silicon Mac include startup, I/O and solving, excluding compilation, conversion and independent judging. [Training](training.txt) took 43.68 ms and 19,545,318 reads. Including this one-time cost gives 49.23 versus 8.63 ms under the tight budget and 59.36 versus 60.38 ms under the larger budget. One training measurement cannot establish a consistent end-to-end speedup. [Timings](times.csv) · [Summary](summary.csv) · [Maps](maps.csv)

## Sensitivity checks

**Cell numbering.** Across 16 random relabelings of the same 125 targets with unchanged memory, mean correct counts rose from 98.56 to 101.63. Thirteen runs improved, one tied and two regressed. The 2,000 pairs showed 119 gains and 70 losses, with about 30% fewer reads overall. Reversed numbering yielded 84 → 100. These are repeated measurements of the same cases.

In relabeling 9, cave 3 on map 7 took the baseline 2,818 reads to prove infeasible from two incompatible starts. The learner exhausted 50,000 reads on hard-to-move starts. On the demonstration cave the same relabeling gave 278 reads untrained versus 335 trained. [Traces](trace.txt)

**Training duration.** Ordering code 2091 after ten tasks and 5576 after 50 or 100 use only their first rule group because each cave has one target. Both prioritize hard-to-move starts. The early tie-break counts actions reaching the goal, constant within the task. The late one counts distinct one-step outcomes. Each successful direction reaches a distinct cell and every blocked direction stays put, so the number of blocks already fixes this count. Dropping the second rule reproduced answers, reads, attempts and rounds at both budgets. In a post hoc sweep of 57 allowed codes, 12 tied at 99 correct under the tight budget, averaging 91.21 over all codes. Under the larger budget 12 reached 107 against the learner's 104. [Fixed-order controls](controls.csv)

**Training composition.** Across all 32 subsets of five families on the original 58 tests, 20 stage tasks alone reproduced the relay gain. Stage and production together solved 53 versus 51 for all tasks. Adding reservoirs displaced an order useful on two tasks. In 17 of 32 shuffles, 50 tasks outperformed 100. Full courses always yielded the same code. These diagnostics did not change training or policy. [Family deletions](FAMILIES.md) · [Order](ORDER.md) · [3,249 fixed pairs](NULLS.md)

## Limits and reproduction

This Goodboy application selects a transferable counterexample order. The adapter, four primitive observations, combinations, score and verification were supplied. One public task with finite deterministic transitions cannot establish cross-domain learning in arbitrary Goodboy programs.

From the project or research archive root, rebuild the frozen toolchain, check inputs, train, predict and compare independently verified results byte for byte. Timings can vary. Full mode also repeats course controls and map diagnostics and regenerates the replay. Temporary directories are removed automatically.

```sh
sh tests/transfer43/recheck.sh
sh tests/transfer43/recheck.sh --all
```

[Source digests](SOURCES.sha256) · [Frozen files](FROZEN.sha256) · [Replay script](../../tests/transfer43/recheck.sh)
