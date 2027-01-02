# Decisions with private information

[Tidewater Bakery](../examples/quay.boy) is a two-day simulation. Tang has promised the last loaf to Lan. Man arrives just before the ferry leaves. Tang knows what is on the shelf and remembers the promise. The shopkeeper has no direct access to either customer's intentions.

The example separates three problems. The compiler determines which question can justify an action. The application learns how to reach a customer. Only the customer can release a reservation.

## Run the example

```sh
make -s -j1 quay
sh tools/quay43/demo.sh
make -s -j1 quay-test
```

The demo works offline. Tests also require Python 3.11 or later. The [results](../evidence/quay43/README.md) include a [local replay](../evidence/quay43/harbor.html) built from the compiled program's output. To generate a new replay after changing the example, run the following command.

```sh
python3 -B tools/quay43/replay.py build/quay build/town.html
```

## Which component makes each decision?

- [counter.boy](../examples/counter.boy) declares three facts, two possible questions and the conditions for three actions. A loaf is available if unreserved or explicitly released. Substitution requires both stock and consent. The [decision policy](../LANGUAGE.md#decisions-under-uncertainty) uses only established facts and the time left.
- [quay.boy](../examples/quay.boy) controls the clock, stock, accounts, promises and visits. Man goes elsewhere tomorrow if breakfast falls through today. Lan sends a neighbor after a broken promise. These are explicit assumptions of the simulation. Resetting customer memory tests their effect.
- [route.boy](../examples/route.boy) uses previously confirmed notes to interpret the words around a place name. It can choose the wrong place or abstain. Its behavior is specific to the application.
- [live.py](../tools/quay43/live.py) passes a request identifier and note to an optional advisor. It can suggest where to call. The transaction still requires a timely call to the right person and a fresh answer.

## Input and output

The first line gives the number of training records, from 0 through 128. Supply that many [records](../tests/quay43/course.tsv), followed by one two-day scenario per line. These two scenarios differ only in Lan's private intention. Tang's actions should match until the first successful contact.

```sh
printf '0\n1 local 1 1 0 0 2 1 - 0 *\n2 local 2 1 0 0 2 1 - 0 *\n' | build/quay
```

| Fields | Values |
| --- | --- |
| 1–2 | Positive request ID and policy. `rush` sells immediately, `keep` holds the loaf, `local` uses local information, `monitor` records advice, `assist` can use it, `request` exports requests and `live` waits for input. |
| 3–4 | Reservation status (0 absent, 1 still needed, 2 releasable) and actual contact point (0 none, 1 dock, 2 workshop, 3 post office). Only the environment reads these values directly. |
| 5–6 | Whether a roll is available and whether Man would accept one, each 0 or 1. |
| 7–8 | Minutes before departure (0–8) and whether to retain customer memory on day two (0 or 1). |
| 9–10 | Recorded answer (`ID:location` or `-`) and simulated delay in minutes (0–60). |
| 11 | Single-token note. `*` permits direct contact. `-` indicates no contact information. |

Each JSON event has a `seen` field identifying its audience. T, M and L represent Tang, Man and Lan. Full snapshots are available to the evaluator. The `end` record reports the request ID, missed sale, broken promise, first-day and cumulative receipts, calls, consultations, local prediction and summary. Money is counted in simulation units.

## Learning from a verified call

The `grow` policy extends `assist` by storing the note and verified location after a successful call, regardless of whether Lan released the loaf. The `short` policy instead tests contiguous fragments in increasing character length, breaking ties from left to right. It only compresses notes up to 32 characters and 128 bytes. A failed, late or mismatched reply teaches neither policy a location.

A process holds at most 128 records. It emits each addition as a `learn` record with ID, location and fragment. The program does not write to disk. A new scenario resets stock and receipts. It never carries permission to sell across transactions.

```sh
python3 -B tests/quay43/return.py build/quay
```

This test replays one verified call, disconnects the advisor and compares the three policies on new notes. The [case analysis](../evidence/quay43/README.md#what-compression-lost) explains why the shortest memory failed.

## Optional external advice

The following command sends one synthetic note using the locally authenticated Codex CLI. Review the [transport](../tools/quay43/advise.py) and [input](../tools/quay43/live.py) first. Use only trusted fictional data. Choose a new audit path for every run.

```sh
python3 -B tools/quay43/live.py build/quay --live --audit build/new-receipt.json
```

Live IDs must increase strictly. After `ask`, the caller supplies one line containing `ID:location delay`. The process pauses during a request and charges one simulation minute per started 60 seconds. Expired responses cannot release goods.

The recorded 28-case comparison runs offline. To collect a new batch, run `python3 -B tests/quay43/letters.py build/quay --live build/new-batch.json --save build/new-pairs.tsv` with unused paths. The current adapter uses the CLI default. Its outputs and latency can differ from the archived run.
