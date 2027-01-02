# Daily settlement for produce crates

## Question and predictions before compilation

A depot starts with 5 clean crates, 2 dirty ones and 3 out on loan. Accumulated fees and total rental age start at zero. After correcting an earlier entry, removing an extra last day or appending more days, does the invoice match a full replay?

Each entry is a decimal u32. Bits 0 through 2 request collection, washing and dispatch. The next two give zone 0 through 3. Higher bits encode the number of new clean crates. Process each day in order.

1. Collect all crates out that morning, mark them dirty and reset their rental age.
2. If washing is requested, clean all dirty crates including new returns at 2 cents each.
3. Add new crates. If dispatch is requested, send all clean crates, including newly washed and purchased ones. Charge 3 plus the zone per crate and a dispatch fee equal to the one-based day number, even for an empty trip.
4. Charge 2 cents per unwashed dirty crate. Increment each outstanding crate's rental age and charge its new age in cents. New dispatches cost 1 cent in rent that day. Opening loans start aging on day one.

Output the low 32 bits of the total in cents initially and after each operation. `A x` appends, `R i x` replaces zero-based entry i, and `U` removes only the last day, preserving earlier corrections. Empty removal does nothing.

Entry 7 sends all 10 crates on day one at a cost of 10 + 30 + 1 + 10. Entry 0 on day two raises rent to 20. Entry 1 on day three collects all 10 and incurs 20 for dirt. Replace day two with 3 to collect and wash, leaving nothing to collect on day three. Remove day three and append 44 to buy one crate and dispatch in zone 1, adding 44 + 3 + 11.

| Operation | Initial | U | A 7 | A 0 | A 1 | R 1 3 | U | A 44 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Invoice | 0 | 0 | 51 | 71 | 91 | 71 | 71 | 129 |

We expected incremental treatment of five integer registers and day position. Compare the explained default plan with batch replay and an independent Python ledger of dispatch batches and dates.

## Results

From the repository root run `sh tests/edits43/independent/2/check.sh`. We also checked `GOODBOY="$PWD/build/goodboy" sh "$PWD/tests/edits43/independent/2/check.sh"`. It uses the Python 3 standard library, runs the same program and edit stream once per mode, and checks every line, count, exit code and plan.

- The default plan reported `affine invoice: 6 registers (including position), 42 u32, right after left` and `edit invoice: 42 words/node, ordered point updates`.
- `--history=batch` still prints the affine analysis but selects `edit invoice: batch replay, explicit baseline`.
- Both modes matched all 2,321 readings, including the empty history, 511 appends, 1,294 replacements and 515 removals. No compilation or numerical failure occurred.
- [7, 0] and [7, 3] both cost 71. Appending 0 gives 101 and 71 respectively. The checker repeatedly edits day two while retaining day three, then removes and replaces the last day.
- Tests cover all 32 × 32 flag and zone pairs for the first two days, with day three fixed at 39. Large values, regrowth and fixed-seed mixed operations extend histories to 129 days. The exact invoice exceeded u32 after 739 edits.

The oracle computes dispatchable stock by subtracting dirty and outstanding crates from total stock. It charges rent by dispatch date and quantity. Python masks only the final result. This agrees with stepwise wraparound because only the input controls branches and all state operations are addition, subtraction or multiplication.

Only valid entries and indices were tested. Invalid commands, bounds errors, long-term memory and runtime were outside scope. The plan comes from the explanation. The test counted neither updated nodes nor hidden state. It checked only the public invoice.
