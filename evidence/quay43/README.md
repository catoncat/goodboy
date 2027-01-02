# Decisions, consent and memory in a two-day simulation

[Run the example](../../design/QUAY.md) · [Input format](../../design/QUAY.md#input-and-output) · [Local replay](harbor.html) · [Paired results](paired.tsv)

The last loaf is reserved. Giving it to a customer rushing for the ferry breaks a promise. Holding it can lose a sale. Asking about a substitute can satisfy both customers, but only if one is available and the buyer agrees. The simulation makes those consequences visible on the second morning.

## What the compiler supplies

The [counter](../../examples/counter.boy) specifies action conditions and the cost of each possible question. The compiler derives the order of questions. Three facts yield eight complete worlds and 64 combinations of evidence. Two distinct rows of budget decisions and a row index occupy 144 bytes, excluding code, labels and runtime.

An independent [observatory example](../../tests/decide43/README.md) checks the same semantics. With one instrument unavailable and budgets of 2, 3 and 6, the first steps are to stop, check the tracking lock and check the sky respectively. At equal coverage the generated policy costs 84 simulated time units across two budgets, against 92 for the best single fixed order chosen in hindsight. A separately chosen order for each budget ties the policy.

`make decide-test` checks 91,648 decisions, 20,736 complete traces and 364,672 state–budget combinations in the planning kernel. The checks overlap.

## What the shopkeeper can know

In the [recorded run](live.txt), a note about registered mail was ambiguous to the local policy. The advisor saw the note and request ID. It suggested the post office after [12.444 seconds](live.json). Only a subsequent call confirming the release allowed the sale. In matched replays, changing the answer to a refusal or reducing the time until departure from two minutes to one prevented the sale.

The [black-box tests](../../tests/quay43/CHECKS.md) exercised 3,321 two-day runs without a prior course, 5,280 pairs of observation prefixes and 144 advice controls. They exposed a malformed-delay crash and an extra reply misread as a new scenario. The replay also hides branch length from individual participants. A reader with the full replay file can inspect every outcome.

## Location prediction

The [application](../../examples/route.boy) learns offline from verified synthetic notes. An independent internal author [prepared 28 new notes](../../tests/quay43/NOTE.md). The [file list](freeze.sha256) includes the first implementation, the revised rules, the course and the evaluation inputs.

| Policy | Correct | Incorrect | Abstained |
| --- | ---: | ---: | ---: |
| Empty course | 0 | 0 | 28 |
| First policy, 24 records | 15 | 6 | 7 |
| Revised, 4 records | 7 | 6 | 15 |
| Revised, 12 records | 13 | 5 | 10 |
| Revised, 24 records | 9 | 3 | 16 |
| Revised with advice on 16 abstentions | 25 | 3 | 0 |

The revision reduced mistakes from 20 to 6 on 126 development cases. On held-out data it also reduced unaided correct answers from 15 to 9. All three remaining mistakes were confident predictions of the dock. None triggered a request for help.

## Effect of advice

Each scenario starts without a substitute, with two minutes remaining and a customer willing to release the loaf. The experiment then reverses only that willingness. The 16 abstentions shared [one batch call](batch.json) lasting 14.943 seconds, charged as one simulated minute. The advisor could see the other notes in the batch. Each comparison reuses the same recorded suggestions.

| Condition, 28 releasable reservations | Breakfast sold | Calls | Broken promises |
| --- | ---: | ---: | ---: |
| Offline | 8 | 11 | 0 |
| Advice recorded only | 8 | 11 | 0 |
| Advice can affect dialing | 18 | 21 | 0 |

Advice recovered ten sales and lost none. All three conditions sold zero reserved loaves when the holder refused. These measurements apply to synthetic cases under a shared delay. Individual network latencies and monetary costs were not measured.

## What compression lost

In a [development test](../../tests/quay43/memory/README.md), the 42nd fragment tried was the shortest that fixed a location error. It transferred across six substitutions within one sentence pattern. Removing one character lost all six corrections. Retaining the whole sentence made eight previously answered notes uncertain.

In the next test a verified call linked a note about the registered-mail counter to the post office. The shortest retained fragment ended one character before the end of the expression for registered mail. Only two matching characters remained in the next note, below the application's matching threshold. The full note kept the complete expression.

| Memory after the call | Correct | Wrong | Abstained | Sales after release |
| --- | ---: | ---: | ---: | ---: |
| No update | 6 | 0 | 6 | 5 |
| Full note | 7 | 0 | 5 | 6 |
| Shortest fragment | 6 | 0 | 6 | 5 |

[Observed decisions](return.txt) · [Later notes](../../tests/quay43/later.tsv) · [Test](../../tests/quay43/return.py) · [Source digests](return.sha256)

All 36 matching refusal scenarios preserved the reservation. The author of the later notes had seen development examples and the first note. Only one case changed. This internal result establishes a failure of the compression rule in this example and says little about longer-term retention.

## Reproduction

Run `make -s -j1 quay-test` to check [recorded totals](results.txt), learning, event visibility, transport failures and replay generation offline. The original transport rejected two unknown event sequences before accepting the third. The [first](transport/first.json), [second](transport/second.json), [third](transport/third.json) and [revalidation](transport/revalidated.json) receipts preserve status, timing and event counts. A successful batch included one nonfatal error notification. Acceptance requires a complete final reply, successful exit, a completed turn and no tool-use event. The published transport example omits provider settings and uses English instructions. New calls may produce different responses.
