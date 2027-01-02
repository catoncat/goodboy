# Mentoring across training cohorts

## Specification and predictions before compilation

A cohort has x students and one dedicated mentor, even if x is zero. Each new student needs two demonstrators from different earlier cohorts. Only a student can demonstrate operations. A student or mentor can demonstrate inspection. Count all eligible triples across the history, without requiring a simultaneous schedule. The device shows the low 32 bits.

For a cohort of size c, let A count earlier students and B count earlier students plus mentors. Subtract the sum of x × (x + 1) for earlier cohorts from A × B to exclude same-cohort pairs. Multiply by c and sum over cohorts. A correction affects the current and later contributions. Positions distinguish equal-sized cohorts.

Let M = 4294967295.

| Sizes | Reading | Check |
| --- | ---: | --- |
| Zero, one or two cohorts | 0 | Too few earlier cohorts |
| 2, 2, 3 | 36 | Each order of the earlier cohorts gives 2 × 3 choices, or 12 per newcomer |
| 2, 2, 3, 1 | 82 | Last cohort adds 7 × 10 − 6 − 6 − 12 = 46 |
| 2, 3, 2 | 34 | Same student total, 17 choices for each of the last two |
| 2, 0, 3 | 6 | The empty cohort's mentor can inspect |
| M, 1, 1 | 4294967294 | Low 32 bits of 2M + (M + 1) |
| M, M, 1 | 0 | 2M(M + 1) wraps to zero |

We expected default incremental maintenance of three strict prefix sums and their products and differences. Compare default, tree and batch after inspecting the plans. The independent Python oracle enumerates the incoming cohort and two distinct earlier cohorts by index and masks only the final integer. Read once when empty and after each append, correction or last-cohort removal. Removing from an empty history has no effect. Removing the last cohort leaves earlier corrections in place.

## Results

From the repository root run `sh tests/edits43/independent/1/check.sh`, or set `GOODBOY=/path/to/goodboy sh /path/to/repo/tests/edits43/independent/1/check.sh`. The checker uses the Python 3 standard library. It runs `run --explain` three times in sequence, checks stdout line counts and values, and inspects the plans on stderr. Manual commands are `+ size`, `= index size` and `-`, one per line.

All three modes on the frozen toolchain matched enumeration on 11,096 readings including the initial state and 11,095 edits. No compilation or numerical failure occurred.

| Mode | Explanation | Result |
| --- | --- | --- |
| Default | `split products of prefix sums, 7 summaries`, `7 words/node, ordered point updates` | Incremental, 11,096 passed |
| `--history=tree` | `7 interval summaries, 1 shared-position branches`, `7 words/node, ordered point updates` | Incremental, 11,096 passed |
| `--history=batch` | `batch replay, explicit baseline` | Full recomputation, 11,096 passed |

Changing [2,2,3] into [2,3,2] produced 51 and 34. Tests also appended after wraparound to zero and corrected the first cohort, removed the last and opened a new one.

- All 256 four-cohort sequences over {0, 1, 2, M} were tested. At every position try each size and check each restoration. Include no-op corrections, repeated cohorts and empty removals.
- Histories reached 33 cohorts. Correct first, middle and last positions around lengths 8, 16 and 32, including 65535, 65536 and 2³¹. Seed 551907 adds 480 mixed steps with full-width random values.
- Coverage is limited to these valid operations and this rule. Incremental selection comes from the compiler's text. Complexity, long histories and bounds diagnostics were unmeasured. Revisit keyword matches if the explanation changes.
