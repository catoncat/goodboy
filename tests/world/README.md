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

## Delta

[Ten rules](../../examples/delta.boy) govern 40 actors with a four-neighbor radius in each direction. [The host](../../examples/delta_run.boy) sets up the holdings and premises, supplies the clock and prints each commit. The following commands run a seven-tick interruption at field 5, then run all paired comparisons.

```sh
make kit
build/goodboy release build/delta examples/delta.boy examples/delta_run.boy
build/delta 1 1 5 2 1
python3 -B tests/world/delta.py build/goodboy --full
```

Arguments are the seed, credit flag, interrupted field (40 for none), oven offset in each group of five and retry flag. The [judge](delta.py) checks every written cell, quantities, payment eligibility and final balances. Run it without `--full` to check a rule change on day 33. A new build must reproduce the earlier receipt before accepting the next tick. Disabling new credit leaves old debt payable. Removing the rule retroactively fails the check.

At seed 1, closure on days 25–31 first changes a committed action on day 28. On day 64 actor 5 owes both local ovens and has no cash. Each oven holds three loaves. The actor has eaten ten times, compared with sixteen in the control. On days 79 and 80 the debts are repaid. Day 81 brings another meal on credit. The interruption changes a whole sequence of events. This comparison cannot isolate the effect of debt alone.

### Access to training

[Groups](group/README.md) infers a candidate restriction from observations and chooses interventions. The checks below derive independent guarantees directly from the rules.

Pass a sixth argument to the host to stop just before that day and list proven zeros for every produced scalar column. The default opening has eight owners, each five positions from the next field. Only a neighbor's field can supply a shift. The native query rules out all 192 combinations of owner, job and partner at radius four. Two shifts are necessary to learn. A larger search budget cannot create an eligible partner.

Run these comparisons from the repository root after `make kit`.

```sh
python3 -B tests/world/access/pairs.py build/goodboy
python3 -B tests/world/access/ablation.py build/goodboy
python3 -B tests/world/union/check.py build/goodboy --full
```

[Paired runs](access/pairs.py) check every commit for 96 days. For a mid-run change they also require the original receipt and identical histories through the preceding day. The last column counts searches stopped at their trial limit.

| Seed 1, oven offset 2 | Trial limit | Owners proven blocked | Owners trained | Meals | Clipped |
| --- | ---: | ---: | ---: | ---: | ---: |
| Radius four | 180 | 8 | 0 | 802 | 844 |
| Radius five | 180 | 0 | 3 | 469 | 2,624 |
| Radius four | 1,800 | 8 | 0 | 804 | 0 |
| Radius five | 1,800 | 0 | 8 | 520 | 0 |
| [Repeat orders](union/README.md) from day 1 | 180 | 0 | 8 | 774 | 1,007 |
| Repeat orders from day 33 | 180 | 0 | 5 | 805 | 946 |

Zero in the proof column leaves the result open. A wider neighborhood links the ovens too. At radius five on day 2, oven 2 orders grain from row 5, then oven 7 buys it from oven 2. Oven 2 buys it back the next day. Blocking just that resale brings both bakes forward from day 4 to day 3, but it can reduce total meals.

The [trade controls](access/ablation.py) keep all ten neighbor slots. With 1,800 trials, disabling grain and bread trades between ovens increases meals from 520 to 783 and bakes from 169 to 262. Meals also increase on seeds 2–4. With 180 trials, the same edit helps on seed 1, hurts on seeds 2 and 3, and ties on seed 4. These controls test one proposed mechanism. They do not select a welfare policy.

### Paired outcomes

Development used seeds 1–8 and oven offset 2. The table reports total meals over 96 ticks for seeds 7001–7024. Each seed runs once with offset 2 and once with offset 1, 3 or 4 in rotation. There are 48 configurations and 24 independent initial cash draws. Wins and losses compare the first row with each alternative, one configuration at a time.

| Rules | Offset 2 | Other offsets | Wins / ties / losses |
| --- | ---: | ---: | ---: |
| Three steps, retries and credit | 18,897 | 18,680 | — |
| No in-kind harvest split | 11,086 | 10,692 | 48 / 0 / 0 |
| No skilled yield bonus | 18,620 | 18,435 | 32 / 1 / 15 |
| One step | 384 | 384 | 48 / 0 / 0 |
| Two steps | 10,322 | 9,428 | 47 / 0 / 1 |
| Defer stale plans | 10,529 | 10,261 | 48 / 0 / 0 |
| Cash purchases only | 17,371 | 17,484 | 48 / 0 / 0 |
| Interrupt field `5 * (seed % 8)` | 18,641 | 18,609 | 27 / 5 / 16 |

A one-step search cannot initiate the intermediate actions in this particular specification. More search costs more. Retries raise attempted extensions from 10,259,818 to 19,076,183. The full setting clips 43,504 searches. In 44 of 48 comparisons an interruption changes at least one count by trade type and pair in the last 24 ticks, counting only exchanges where both actors are outside the field's radius. This measures sensitivity. Meal counts do not model nutrition, welfare, or survival.

## Independent controls

* Run `python3 -B tests/world/seek/repair/check.py build/goodboy` to compare a [repair shop](seek/repair/seek.boy) with guarded intents and a procedural implementation on 5,832 inputs at two reward settings. A tube is useful only if there is a free bay somewhere. Omitting the bay check in the hand-written policy causes 144 wrong traces. The search policy uses 54 lexical tokens against 180 for explicit guards. Including the shared host and schema gives 559 versus 685. A single-ticket implementation without a world journal needs only 305 tokens. These counts exclude the compiler and standard library.
* Run `python3 -B tests/world/seek/scale/test.py build/goodboy` on macOS or Linux for fresh-process relay and idle measurements. The 1,000-relay trial checks 512,000 commits and 128,000 retries with pruning every eight ticks. It exercises a much smaller decision space than Delta. One edge and two scalar columns fit at 46,339 rows and exceed the logical address limit at 46,340, even with radius one.
