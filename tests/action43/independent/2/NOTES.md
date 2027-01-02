# Six slides in a sealed cartridge

## Problem and predictions recorded before execution

An archive must digitize six square-mounted slides in the correct orientation. Three are horizontal (H) and three vertical (V). All 20 orders are possible. The cartridge has an opening at either end. A slide in the middle cannot be removed directly. The standard scanner starts with a horizontal holder. A slower scanner adjusts orientation automatically. All operations share one arm, run in sequence, and take an integer number of ticks.

| Action | Ticks | Effect |
|---|---:|---|
| Read the code on either end | 1 | Report H or V, leaving the slide in place. |
| Turn the holder | 2 | Switch the standard scanner between horizontal and vertical. |
| Feed either end to the standard scanner | 1 | Remove that slide. A mismatch is illegal. |
| Feed either end to the automatic scanner | 4 | Remove the slide silently. The standard holder stays as it was. |

An attempted feed cannot serve as a probe. The job ends with an empty cartridge. The holder may stay in either position. Only the deadline changes. First guarantee completion on every order, then minimize the worst-case number of reads. The program sees only the codes it requests.

The checker recomputes these predictions independently.

- At 17 ticks, expect a guaranteed solution with at most 5 reads. Alternating orders require repeated changes of orientation.
- At 16 ticks, expect no guarantee. With a known order, processing left to right costs at most 18 ticks even with a turn for every slide. An independent check will establish a tighter bound for each order.
- At 22 ticks, expect 2 reads in the worst case. At 24 ticks the automatic scanner alone needs no reads.
- Unexpected replies and premature EOF should produce exit 2 without `done`.

## Reproduce

Run `sh tests/action43/independent/2/check.sh` from the toolchain root. Set `GOODBOY` to override the default `build/goodboy`. The checker needs Python 3 and a POSIX environment. It creates a temporary directory under the working directory, runs `plan` for each deadline, passes only the new file to `release`, and cleans up after each run.

## Independent check

`slides.boy` generates orders from the three vertical positions and tracks only the remaining sequence and holder orientation. `judge.py` independently filters all six-letter H/V strings for equal counts. It uses a set of original order IDs and a remaining interval to compute the minimum guaranteed time under each read limit.

- An automatic scan shortens the interval and keeps all IDs. The standard scanner requires unanimous agreement on the orientation of the end slide. Turning the holder can wait until a standard scan because it affects neither reading nor automatic scanning. Two successive turns waste time.
- A read partitions the IDs by orientation. Add one tick to the larger remaining time. A read with a single possible answer provides no information. Five distinct positions determine the last one.
- Minimize over legal choices. Read limits 0 through 5 give **24, 24, 22, 22, 20, 17** ticks. Starting from a single known order, the maximum of the 20 individual minima is only 12 ticks. The 16-tick failure comes from missing information.

## Frozen toolchain results

| Deadline | Worst-case reads | Longest elapsed time | Distinct reply sequences |
|---:|---:|---:|---:|
| 16 | No guarantee, exit 3, no output file | — | — |
| 17 | 5 | 17 | 20 |
| 18 | 5 | 18 | 17 |
| 19 | 5 | 19 | 19 |
| 20 | 4 | 20 | 8 |
| 21 | 4 | 21 | 8 |
| 22 | 2 | 22 | 3 |
| 23 | 2 | 22 | 3 |
| 24 | 0 | 24 | 1 |

Each of eight programs ran on all 20 orders in fresh processes, for 160 runs. The checker removed slides from a deque according to the actual commands and returned an orientation only on request. Every path emptied the cartridge on time with correct orientation. Worst-case read counts matched the independent calculation. For each program using reads, the checker selected a longest interaction and tested EOF and an unknown value at the last question. All exited 2 without announcing completion.

At 20 ticks, `HHHVVV` and `HVHVHV` both start with H and V at the two ends. The program scans the first slide from the left with the standard scanner and reads the newly exposed left end. On H it scans left again before turning the holder. On V it turns first. Both paths can send the last three slides to the automatic scanner. The complete response sequences for `HHHVVV`, `HHVHVV`, and `HHVVHV` coincide. The middle three positions need never be distinguished.

## Limits

The model assumes accurate counts, reliable codes, fixed durations, and no new slides. It covers six slides only. It does not test equipment failure, variable hidden durations, or search capacity. The checker enforces legality, the deadline, and worst-case reads while allowing ties. The number of reply sequences and longest elapsed time describe this run and may vary across equally good plans.
