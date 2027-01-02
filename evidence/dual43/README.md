# Planning after a correction to the input history

The [print shop](../../examples/printshop.boy) declares a batch calculation of maintenance downtime, a set of presses and a delivery goal. The compiler derives updates for earlier records. The planner chooses an action from the remaining time and the information available to the operator.

## Reproduce the decision

```sh
make -s -j1 kit
(
  set -eu
  d=$(mktemp -d)
  trap 'rm -r "$d"' EXIT
  build/goodboy controller "$d/shop" examples/printshop.boy
  "$d/shop"
  printf 'wide\n'   | "$d/shop" 2
  printf 'narrow\n' | "$d/shop" 2
  "$d/shop" 2 4 || test "$?" -eq 3
)
```

The shift has 12 ticks left. Each 1 in the log represents a jam. The longest consecutive run of jams determines the repair time. Arguments add missing jams at zero-based positions. Checking the roll width costs one tick, the wide and narrow presses need seven and six ticks respectively, and the universal press needs ten. The objective is to finish for either roll width with the fewest questions in the worst case.

| Corrections | Log | Ticks left | Result |
| --- | --- | ---: | --- |
| None | 110101 | 10 | [Use the universal press](../../tests/action43/outputs/print-0.boy) |
| 2 | 111101 | 8 | [Ask the width and use a specialized press](../../tests/action43/outputs/print-1.boy) |
| 2, 4 | 111111 | 6 | No guarantee. Exit 3 without an action. |

Each start of `controller` applies corrections to the original log and solves again. With fixed parameters, `plan` can emit a standalone program containing only actions and branches on visible answers. The [integration test](../../tests/dual43.sh) waits for a question before responding and checks that an unknown reply exits with status 2 without further action.

## Is the information useful?

A measurement may itself change the state. A strobe can show the direction of rotation while advancing a display. The masked control retains the action, cost and legality but gives the same answer for every nonempty reading.

| Condition | Guaranteed completions out of 256 |
| --- | ---: |
| No query actions | 106 |
| Query actions with masked replies | 117 |
| Branches on actual replies | 166 |
| Evaluator reveals the hidden start | 218 |

Of the 60 additional completions, 11 required the action alone and 49 needed the information. For budgets of zero, one, two and three questions, 106, 49, 8 and 3 tasks respectively needed that many in the worst case. The remaining 90 had no guarantee.

The [evaluator](../../tests/action43/check.py) expands histories with increasing question budgets. The [planner](../../compiler/action.boy) merges equal states and retains the tighter deadline. For 503 possible starts across the 166 feasible cases, the evaluator checked both generated programs and controllers for legality, time, goal and worst-case query count. See the [masked results](masked.txt) and [method](../../tests/action43/README.md).

## Independent cases

Separate internal authors specified expected outcomes before running the frozen implementations. The planning cases exercise 24 configurations.

| Mechanism | Feasible | Replays | Boundary |
| --- | ---: | ---: | --- |
| [Six-position ring](../../tests/action43/independent/1/NOTES.md) | 1/3 | 12 | One missing reflector makes two starts indistinguishable with incompatible goals. |
| [Slide carousel](../../tests/action43/independent/2/NOTES.md) | 8/9 | 160 | At 17, 20, 22 and 24 ticks the worst case needs 5, 4, 2 and 0 readings. |
| [Four-sided column](../../tests/action43/independent/3/NOTES.md) | 10/12 | 80 | At eight ticks the narrow mask permits two questions. The wide one needs another tick. |

All 252 complete replays passed. Five infeasible cases exited with status 3 and produced no file. At 15 ticks the column can [bring all eight starts to one face](moon-15.txt) without a question.

| Editable history | Edits | Observations per mode | Derived state per segment |
| --- | ---: | ---: | --- |
| [Shift mentoring](../../tests/edits43/independent/1/NOTES.md) | 11,095 | 11,096 | Seven values from products of prefix sums |
| [Crate settlement](../../tests/edits43/independent/2/NOTES.md) | 2,320 | 2,321 | 42 values composing ordered transforms of six quantities |
| [Archive transcription](../../tests/edits43/independent/3/NOTES.md) | 14,227 | 14,228 | Break flag, leading run, trailing run and internal peak |

A [converging example](../../tests/action43/converge.boy) exposed a generator bug. Its first question has 64 answers with identical continuations. Duplicating the continuation produced 2,003,795 bytes and 4,033 reads, exceeding the front end's 1 MiB limit. Sharing it took 32,588 bytes and 64 reads. [Measurements](convergence.txt) · [Regression](../../tests/action43/smoke.sh)

## End-to-end cost

The [initial tree](pilot-tree.txt) took 6.047 ms for 48,064 edits to a sum, behind recomputation at 3.848 ms. The [revised implementation](pilot-delta.txt) specializes simple updates. Times below are median milliseconds over seven warmed processes on an Apple M4 with macOS and Apple Clang 21. Input order alternates. Startup, edits, checksums and final output are included. Compilation and cold start are separate.

| Computation | Width | Edits | Automatic | Without delta and prefix-product passes | Recompute | Handwritten |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Parcel pairs | 64 | 300,064 | 3.925 | 11.027 | 73.516 | 3.335 |
| Weight sum | 64 | 300,064 | 2.779 | 10.187 | 3.784 | 2.654 |
| Transcription | 16 | 60,016 | 5.632 | — | 5.894 | — |
| Transcription | 256 | 60,256 | 5.807 | — | 19.664 | — |
| Transcription | 1,024 | 61,024 | 6.175 | — | 69.844 | — |

The parcel case ran 18.7 times as fast as recomputation, with handwritten code faster still. It took 107.559 ms to compile and 260.874 ms on its first run. At width 16 the transcription timings overlapped. [Full measurements](measure.txt)

A 91,360-byte controller took 179.426 ms to build and 221.363 ms for the first direct action. Later medians were 2.993, 2.302, 2.318 and 2.523 ms for direct, wide, narrow and no-guarantee cases respectively. Generating the alternative fixed program required 492.944 ms of planning and 83.526 ms of compilation. Its first wide branch took 211.817 ms. Answers were scripted. [Binding costs](binding.txt)

## Verification and scope

```sh
make -s -j1 dual-test
python3 -B tests/action43/timing.py
python3 -B tests/edits43/measure.py --width 64 --cycles 100000 --rounds 7
for n in 16 256 1024; do
  python3 -B tests/edits43/measure.py --case pages --width "$n" --cycles 20000 --rounds 7
done
```

The [planner](../../design/ACTION.md) permits up to 64 starts, 64 actions and 64 ticks with positive durations. Exit 4 means search capacity ran out. The guarantee assumes the declared readings and transitions. [History updates](../../design/EDITS.md) require a supported pure computation and access to the old values. Some legal aggregates fall back to recomputation.

[Portable build](portable.log) · [Integration checks](verification.log) · [Earlier language tests](legacy.log) · [Author tool versions](author-tools.tsv)

The [first planning](action-first.sha256) and [first edit](edits-first.sha256) manifests describe separate historical copies with different front ends. They refer to the original preview layout. Reconstructing them requires the corresponding preview, its `action-freeze.diff` or `edits-freeze.diff` patch, and for planning its first Makefile and action reference. For the current checkout use the test target above.
