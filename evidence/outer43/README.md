# Learning a world without instructions

[Task 101](../learn43/README.md) raised a broader question. After changing the expressions, operations and tasks, can experiments alone reveal exploitable structure? These offline Python prototypes use research-defined hypothesis classes and tests. Interaction determines which dependencies, tables and reverse operations to use in each world.

## Explore actions, then navigate

Six displays each show one of seven values. A query supplies any state and one of five anonymous buttons and returns the next state. Independent sets S and U each contain three worlds. Strategies P, Q, R and T received the [same protocol](../../tests/outer43/README.md) and public exercises. A separate process communicates over pipes and cannot see the task generator, world name or solution. Development directories shared machine permissions. [Frozen plan](plan.md) · [Task specifications](prompts.md) · [Experimental groups](sessions.tsv)

Discovery allows 256 probes and a snapshot of at most 128 KiB per world. Each of 24 tasks restarts from that snapshot with 384 additional queries. No test experience is written back. Cold starts can relearn with 395 probes per task. The respective total limits are 9,472 and 9,480 queries, with 2 CPU seconds per world including discovery. A random walk of 5–10 steps sets the goal. The judge replays any proposed route of at most 16 actions.

| Initial six worlds | Cold solves | Matched memory | Mismatched memory | Queries, cold → including discovery |
|---|---:|---:|---:|---:|
|Breadth first|3|—|—|56,290|
|[P](agents/P/REPORT.md)|104|109|0|34,876 → 14,322|
|[Q](agents/Q/REPORT.md)|76|77|3|46,708 → 28,103|
|[R](agents/R/REPORT.md)|105|114|15|43,481 → 16,534|
|[T](agents/T/REPORT.md)|100|102|1|43,855 → 18,800|

Each solve column is out of 144. T submitted 2 wrong routes cold, 0 matched and 4 mismatched. Other methods submitted no wrong routes. R's CPU dropped from 1,247 to 903 ms. Judge wait and wall time are separate. [Costs and errors](cost.csv) · [Routes](routes.csv) · [Hypotheses and counterexamples](hypotheses.csv)

All four try to explain a single output column with a small set of inputs. R allocates 49 probes per action so each pair of columns takes each of the 49 possible values once. Any two columns can therefore explain these readings with a lookup table. R adds two challenge points and tests further as needed. For S2's first action, input (5,5,1,2,1,3) falsified the fourth column's affine prediction of 6. The reading was 1. R retains unexplained columns for recovery with later evidence.

**A control can fail too.** On U2, R solved 3 cold, 12 matched and 14 mismatched. The cold version spent 255 probes relearning. [Disabling discovery](verification/no_discovery.csv) and searching directly also solved 14. In the other five worlds direct search solved only 1/120 against 102/120 with matched memory. Probing has an opportunity cost.

## Synthesizing reverse programs

- [X](../../tests/outer43/eliminate.py) finds equations with one remaining unknown among learned dependencies, enumerates every context and accepts only uniquely reversible steps. The first version considered up to three inputs. S2 went from 6 to 24 solves. On task 2, start 134641 and goal 235112, the previous method exhausted 384 probes. X used 66 and returned 2102232. The [trace and derivation](verification/XS2.json) include an inverse table per action. S2 was now a development case.
- On 72 [fresh V tasks](transfer.md), both R and X solved 45. V0 needed four inputs. [Y](../../tests/outer43/late.py) deferred separable terms as instructions and improved the already seen V0 from 8 to 24. For each of [V0](verification/YV0.json) and S2 the forward predictor and synthesized inverse each passed 588,245 checks over 117,649 starts and 5 actions.
- On three [new Z worlds](last.md), R, X and Y each rose from 49/72 to 61/72, with 24, 24 and 13 solves after learning. Queries fell from 22,016 to 8,220 in all three. Neither reverse extension added solves here. Mismatched memory solved 14 on Z2, another case for saving time for direct search. [Data](final/cost.csv)

## Finding a scale for unordered symbols

[Philipona, O’Regan and Nadal](https://redwood.berkeley.edu/wp-content/uploads/2020/08/philipona-oregan-nadal-out-there.pdf#page=1) studied how sensorimotor dependencies reveal dimensions of spatial transformations in simulated systems. This separate discrete experiment treats the observation coordinates themselves as hypotheses.

The learner sees symbols comparable for equality, a start and buttons. Labels have no numerical meaning. The learner can still count, compare and compose operations. For N symbols and B buttons it may query at most 2N + 2B times. Each table is relabeled 40 ways. Counts cover unqueried inputs. Different queries produce different denominators, and 40 labelings share one table. [Plan](measure-plan.md)

1. The [first ruler](../../tests/outer43/ruler.py) defines a unit by a repeatable action. The second adds coordinates when one cycle cannot reach every reading and allows a full turn to shift an existing coordinate. On a 4 by 6 development world, version one was right 543 times and abstained 6,571 times. Version two was right 5,120 times with no errors or abstentions. [Development](scale-dev/scores.csv)
2. On W0, version two had 3,068 correct, 528 wrong and 4,164 abstentions. On W1 it abstained on all 10,048. [Initial measurements](scale-blind/scores.csv) Version three dropped commutativity, chose buttons to measure fully, composed sequences to mimic others and used disagreement to look for counterexamples. The [implementation](../../tests/outer43/transport.py) allows up to 512 transformations. Retesting W0 gave 5,922 correct and 558 wrong. W1 had only 10 correct and 18 wrong. [Retest](scale3/scores.csv)
3. On Z's second fresh table, version two had 3,060 correct, 73 wrong and 3,845 abstentions. Version three had 3,726 correct, 0 wrong and 3,074 abstentions. Adding in arbitrary display order with the same queries got only 192 right. In one [trace](scale-last/1-3.json), sequence 010 mimicked another button. On Z's other tables version three abstained on all 7,580 and 11,227 cases. [Replication](scale-last/scores.csv)

Useful coordinates and actions emerged in some finite systems. The experiment does not establish discovery of natural numbers or a general ability to select the right hypothesis class.

## Offline replay

Run from the research bundle root. The script creates a fresh directory, checks frozen files, rebuilds the experiments, compares tables except for timings and rechecks 3,960 route or abstention records. Two inverse programs receive exhaustive state checks. [Log](verification/replay.log)

```sh
nice -n 15 python3 -B tests/outer43/replay.py "$(mktemp -d)/outer"
```

Related work covers [partial observation of a previous generation](../culture43/README.md) and [uniqueness of explanations](../cert43/README.md).
