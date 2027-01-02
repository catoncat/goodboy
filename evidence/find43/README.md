# Compiler revisions driven by counterexamples

A single frozen compiler found verified implementations for **10 of 12** new constraint programs. Formula fitting alone solved four. The six additional solutions preserved the original conditions and changed candidate order. For three independently authored four-level loops it inferred incremental state twice.

In Goodboy 0.4.3-dev, the front end derives observations from source, proposes implementations, finds counterexamples and generates code during checking. The author provides semantics without samples, update formulas, search scripts or model access. These features work independently of the earlier [eight-switch application](../open43/README.md).

## Examples

```sh
make -s -j1 kit
build/goodboy run --explain examples/cartons.boy
build/goodboy run --explain examples/settlement.boy -- 10 2
printf '023-13\n' | build/goodboy run --explain examples/event_charges.boy
```

### State what counts as a solution

```text
discover fn cartons(units: u32) -> u32 over (257u) {
    first boxes in 23u { boxes * 12u >= units }
}
```

The [carton trace](cartons.log) starts with 0 and 1 items and proposes `boxes = units`. Two items fit in one box. After five distinct inputs including this counterexample and neighbors, the proposer derives `(units + 11u) / 12u`. An independent interpreter evaluates 257 reference results before the compiler installs a guarded replacement. Out-of-domain calls retain sequential search. Changing capacity to 16 yields `(units + 15u) / 16u`. The [early design comparison](early-design.md) shows how preserving existing code can preserve a business error.

### Learn a search order

[Settlement](../../examples/settlement.boy) is allowed only on days 3 and 11 of a 14-day cycle. The [trace](settlement.log) shows three stages in the search for the earliest eligible date.

1. A formula predicts 11 for filing day 10 with two days' notice. The correct date is 17.
2. Bisection fails for filing day and notice both zero. Day 26 is unavailable but day 3 works. Moving right on failure can discard the answer.
3. A residual of 8 suggests that the answer differs from the prediction by a multiple of 8. A residual of 14 reduces the common stride to 2. Searching odd days preserves the first solution for all 744 inputs and cuts predicate evaluations from 39,868 to 19,934.

Monotonicity is not assumed. Each bisection probe must avoid new traps and retain the first solution. Stride search preserves an ordered subsequence. If the original first solution remains, all earlier probes were already safe under sequential evaluation. If formulas, bisection and strides all fail verification, the [planner](../../compiler/first_plan.h) uses the original program. It never consults task names.

### Infer sufficient state

[Event charges](../../examples/event_charges.boy) uses three nested loops. The event sequence `[0,2,3]` refutes the initial assumption that all prefixes can be discarded. Two distinguishing continuations give four counter classes. Weighted state needs only two auxiliary sums for opening charges and confirmed combinations, plus the total and undo log. See the [trace](event_charges.log).

In [clearing](../../tests/find43/independent/heldstream/clearing.boy), merging only prefixes with identical futures requires widths 8, 48 and 32. The 88 counters exceed the budget of 63. The [first run](stream-first.txt) fell back to batch computation and timed out on a long history after 30 s.

The second version lets a prefix contribute to multiple future responses. At each depth, it reshapes residuals into an event-by-suffix matrix. The nonzero pivot with the fewest factors of two has a power-of-two factor dividing every entry. Only its odd part needs inversion modulo 2³². Each iteration extracts a reusable row, records coefficients and repeats on the residual. The weighted widths 8, 36 and 8 total 52 within the same cap. All 4,096 tuples and the long history passed. An [independent mathematical check](linear-check.log) and [separate derivation](../../tests/find43/independent/auditlinear/NOTES.md) agree on these widths. Global minimality is open.

Each tuple is checked separately against batch cost. At every depth the state sums contributions from existing subsequences. Each new subsequence uniquely appends one event to an earlier subsequence. Descending updates prevent reusing the new event. Undo subtracts in the reverse order so predecessors are already restored. This induction applies to every representable history for the recognized loops. Finite runs check that code generation respects the construction.

## Evaluation protocol

[Independent implementations and checks](parallel.csv) covered differential testing, semantics, problem generation and mathematical review. Separate directories on a shared machine, frozen snapshots, file digests and deferred imports provided procedural isolation. The study measured neither OS-level isolation nor parallel scaling.

The [first plan](plan.md) and [compiler digests](freeze.sha256) preceded two independent scalar sets. Streaming had a [separate freeze](stream-freeze.sha256). Those sets then became regressions. The [second plan](second-plan.md) and [digests](second-freeze.sha256) preceded 12 new constraints and three new streams. Examples from a common source are correlated. These are internally authored studies without production validation.

After round 2, compact transition tables reduced generated code for large graphs. Proposal, learning, selection and validation stayed fixed. The [delivery digests](delivery.sha256) identify that engineering change. Replay restores both frozen versions and separately tests the delivered executable. Local timings are reported separately.

## Round 1

Each cell gives formulas passing full-domain equivalence / formulas installed after the node limit.

| Policy | Development 37 | New pure functions 48 | New constraints 24 |
| --- | ---: | ---: | ---: |
| Single guess | 3 / 3 | 0 / 0 | 0 / 0 |
| First counterexample per round | 21 / 20 | 17 / 14 | 2 / 2 |
| Counterexample, neighbors and axis endpoints, frozen | 24 / 20 | 22 / 15 | 2 / 2 |
| All experimental policies | 25 / 22 | 21 / 19 | 2 / 2 |

[Development](development/scores.csv), [48 functions](first/blind/scores.csv) and [24 constraints](first/future/scores.csv) include candidate and combination results plus compressed round logs. A–F and K were developed independently. P searches residuals for periods, I recovers numerators and offsets using rounding constraints, and R repairs local errors. The selected combination was F, K, P, I, R. Corner repairs alone could turn division into long staircases. An independent [x / 372 case](../../tests/find43/independent/review/cost.boy) produced 68 live nodes in the early prototype. The delivered version caps size and additional verification work.

Active sampling installed only one extra formula across both new sets. All 17 installed formulas required revision after a refutation. Enabling every policy installed more pure functions but slowed batch compilation. The [function](first/blind/cost.csv) and [constraint](first/future/cost.csv) timings cover one front-end startup, interpretation and validation. They exclude C compilation and linking and provide no stable throughput estimate.

The [independent function judge](first/blind/answers.json) and [constraint checks](first/future/answers.json) matched delivered output digests across 51,053 in-domain inputs. Fallback counts toward correctness but receives no discovery credit.

## Round 2

| Constraint programs | First guess | v1 formula | Direct formula | Bisection | Stride | Source |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 24 regressions | 0 | 2 | 2 | 6 | 5 | 11 |
| 12 held out | 0 | 4 | 4 | 4 | 2 | 2 |

The first two columns are controls. The last four are mutually exclusive outcomes. The [new cases](second/additional/scores.csv) cover settlement, printing and cloud capacity. Sequential, single-guess, v1 and default outputs matched [independent formulas](second/additional/answers.json) for 10,255 inputs. Over one full-domain sweep of each of the six changed search plans, predicate evaluations fell from 168,670 to 58,156. Settlement calendar 0 and cloud function 10 retained the source. See the [compilable programs](second/additional/test.boy), [constraint regressions](revisit/future/scores.csv) and [pure function regressions](revisit/blind/scores.csv).

| Independent four-level loops | v1 | v2 | Outputs checked |
| --- | --- | --- | ---: |
| Permission audit | Batch | 39 weighted states | 326 / 326 |
| Shuttle quote | Batch | Batch | 326 / 326 |
| Chiller charges | Batch | 37 weighted states | 326 / 326 |

All exceeded the counter budget. Both constructions exhausted the current limits for the [shuttle](freshstream.log). A smaller representation may still exist. Other checks cover [3,128 histories and 18,791 readings](stream.log), [first independent application](heldstream.log), [out-of-domain behavior and error order](first-contracts.log), [traps](first-safety.log) and [differential tests](differential.log).

## Costs and regressions

Darwin arm64 release builds ran six alternating pairs after warm-up. Each cell is the paired median of sequential time divided by default time, including startup, I/O and exit. Full-domain workloads used 786,432 calls and small-input runs 393,216. These are separate development workloads.

| Program | Uniform domain | Early hits | Change |
| --- | ---: | ---: | --- |
| 16-item cartons | 5.02× | 1.05× | Direct formula |
| Departures | 11.74× | 1.49× | Periodic formula |
| Increasing savings | 1.99× | **0.51×** | Bisection |

Savings with low targets lost all six pairs, at 6.60 ms default versus 3.34 ms sequential. The compiler estimates cost under a uniform domain. Use `--discovery=source` for clustered small inputs. Three existing pure functions showed little paired gain. [Round 1](first-timing.json), [round 2](second-timing.json) and [pure function retest](scalar-second.json) retain all samples. Results do not predict CompilerBench performance.

Stream timing repeated eight deterministic sequences and checked 2,608 readings per run over six alternating pairs. Both shuttle paths stayed batch. Emitting one instruction sequence per edge took about 988 and 645 ms to compile and link the audit and chiller applications. Tables grouped by event above 128 weighted transitions retained update order. Retests took about 91 / 80 and 102 / 84 ms. Final runtime ratios over batch were about 2.97× and 3.01×. Cache and system load caused substantial initial variation. These programs were already known at retest. [Unrolled](stream-unrolled.json) · [Packed](stream-packed.json) · [Delivery retest](stream-repeat.json)

## Scope and reproduction

The compiler chooses specific formulas, distinguishing suffixes, weighted quantities, transitions, strides and fallback without model assistance. Developers supplied the possible constructions, observations, budgets and switching rules. Finite observations cannot establish arbitrary unknown laws. The system cannot invent arbitrary learners.

See [syntax and limits](../../LANGUAGE.md), [proposal and verification](../../compiler/discovery.h), [first feasible value](../../compiler/first_plan.h), [prefix learning](../../compiler/residual.h), [weighted state](../../compiler/weighted.h) and [compact code generation](../../compiler/edge_loop.h). Only the research judges and replay tools need Python 3.11+.

```sh
make -s -j1 kit
sh tests/native43/discovery.sh
nice -n 15 make -s -j1 find-study
nice -n 15 make -s -j1 test
sh tests/native43/offline.sh dist/goodboy-0.4.3-dev.tar.gz
```

[Replay](../../tests/find43/replay.py) checks digests, per-task scores, compilation and complete outputs. The fallback record preserves the original long-history timeout without another 30-second wait. For integrated results see the [replay](replay.log), [regressions](regression.log) and [offline environment](offline.log). Mathematical and graph checkers had path-only adaptations, distinguished by original digests. Measure timing in fresh scratch directories without competing workloads.

```sh
out=$(mktemp -d)
nice -n 15 python3 -B tests/find43/independent/scale/measure.py "$PWD/build/goodboy" "$out/constraints"
nice -n 15 python3 -B tests/find43/independent/verify/bench.py "$PWD/build/goodboy" "$out/scalar"
nice -n 15 python3 -B tests/find43/stream_cost.py "$out/streams.json"
```
