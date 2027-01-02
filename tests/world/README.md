# World regression tests

Run `make world-test` from the repository root. The compiler, scheduler, and predictor run offline. The Python judges reconstruct expected behavior independently. Use `make kit && sh tests/world/native.sh` for the subset that needs only the native toolchain.

## What the declarations remove

[Scan](notation/scan.boy) and its [procedural control](notation/plain.boy) use the same scheduler, store, and predictor. Each runs two queue configurations and three policies. [Expected events](notation/expected.in) cover 36 ticks per implementation, including three attempts to take a page from a busy tray. The compiler rejects an edit that reads another scanner's private reply. A raw cell offset in the procedural control provides no such check.

| Source measured by [the checker](notation/check.py) | Initial lexical tokens | Change delay | Save tray and pause |
| --- | ---: | ---: | ---: |
| Declarations | 124 | 1 | 14 |
| Direct library calls | 391 | 1 | 13 |

The last two columns measure token edit distance from the original source. Counts exclude the common driver and shared library. The declarations shorten the initial program. Neither edit gets cheaper under this measure. These counts say nothing about authoring time.

## When to seek evidence

[Radio](radio/radio.boy) follows a hidden signal. One actor samples it and a second acts on the prediction available at the beginning of the tick. The [test](radio/check.py) runs 566 streams and checks all 85,134 ticks. On 112 permanent switches in either direction, both policies take 20 samples and abstain twice. Sampling every seventh tick averages 18 wrong actions. Sampling every eighth tick and checking again after a disagreement averages 6.5.

Both policies have blind spots. In the eight-tick schedule, a signal that returns to normal precisely on sampling ticks causes 56 mistakes and zero observed errors. Rotating the sample time exposes this pattern but admits another one. The application chooses the schedule. The learner only revises a prediction from committed observations.

## History and contention

- [Relay](relay.boy) changes a depot value to itself. Only a write to the chosen depot invalidates pickup. An invalidated attempt leaves no lesson, reply or phase change.
- [Witness](witness.boy) obtains 12 simultaneous replies. All actors originally abstained. Comparing those replies to a predictor already updated by earlier commits used to create three fictitious mistakes.
- [Endurance](endurance.py) checks 1,000 indexed actors and 2,000 pending intents through 1,800 ticks with explicit pruning every 30 ticks. Without pruning, the full journal rejects 1,000 updates. They succeed on retry after compaction. This measures a small, regular workload with bounded history.
- [Kilns](kilns.py) reconstructs four histories of 97 snapshots each from the rules. Under strict shift matching, closing one kiln for one opening leaves output unchanged at 280 batches while changing 19 final supplier relationships. The aggregate alone cannot detect the difference.

## Replacing the program

Run `sh tests/world/replay/check.sh` after `make kit`. The [first program](replay/first.boy) accepts a delayed reply even after the ticket changes. The [revision](replay/revised.boy) checks ticket identity and expiry before acting. Both builds replay the same first two ticks. Four claims are still waiting and four replies have been recorded at the handoff.

The [host](replay/host.boy) checks the entire receipt before reading any new ticket changes. All 16 subsets of replaced tickets are checked against an independent outcome table. The revised program only sends a claim for the fourth ticket when it remains unchanged. A modified delay, privacy change, extra historical write, extra lesson, open branch or pruned journal prevents handoff.

## Exchanging resources

The [market judge](seek/oracle.py) enumerates legal paths to depth three with an immutable state per node. It orders alternatives by exact rational value, checks the first step against earlier writes and verifies every cell after each commit. Run it independently with `make kit && d=$(mktemp -d) && python3 -B tests/world/seek/oracle.py build/goodboy "$d"`. The two generated files in that directory are disposable.

| Variant | Actor decisions | Commits | Stale proposals deferred | New searches after contention |
| --- | ---: | ---: | ---: | ---: |
| Unit costs | 768 | 599 | 169 | 0 |
| State-dependent costs | 768 | 610 | 158 | 0 |
| State-dependent costs with `settle` | 768 | 768 | 0 | 131 |

The three variants run separately. Different early commits alter the subsequent inputs. The market includes a last-resort action that can always commit. The [hall](seek/hall.boy) tests a change of partner on retry. The [budget case](seek/budget.boy) has two searches for the same actor on one tick. Looking at the last trace alone would miss a clipped search.

[Two workers](seek/tool.boy) share one tool. In 16 ticks the original retry policy at `f72df23` committed 32 loans and made no parts. Each second worker borrowed the tool straight back. Checking for a retry that restores the opening values gives eight parts, matching `advance`. A [reservation until first use](seek/reserved.boy) gives twelve. A different priority order that put all terminal steps first gave sixteen, but reduced mean meals from 791.75 to 777.5 on eight development runs of the town. The priority change was discarded. More commits alone do not establish progress.
