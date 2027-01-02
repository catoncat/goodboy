# Estuary

Forty residents share nine places. Travel, nutrition, paid work, study,
trade, favors and informal credit all take turns in the same clock.
Run from the project root after building the kit.

```sh
build/goodboy release build/estuary examples/estuary/*.boy
build/estuary 37 224 0 2 > build/lives.log
build/estuary 37 224 0 2 54 1 37 2125 > build/without.log
sh tests/world/estuary/check.sh
```

Arguments are the seed, ticks (eight per day), policy flags and output
detail. Use 0 for final state, 1 for events and nightly states or 2 for
every tick. For each intervention append a tick, kind, target and value.
Kind 0 closes a site for that many ticks. Kind 1 masks a receipt for
one resident. Kind 2 invites someone to a destination. Kind 3 posts a
request for help. Time starts at 1 and rows start at 0.

## A memory that changed the next sale

At tick 48 person 5 pays person 37 in full. Nothing is owed. At tick
54 they meet in the fields. In the first run the seller remembers
receipt 2125 and extends another two coins of credit. In the second
run only the seller loses access to that receipt. They refuse the same
bid. The buyer gathers grain and cooks, eating on tick 58 instead of
55. By day 28 the buyer has eaten 40 times instead of 41. This is a
selected example from an unprompted run. Several other sales survived
removal of a repayment receipt because other grounds for credit remained.

[The replay checker](replay.py) independently reconstructs inventory,
money, trips, debts and sources from the stream, compares the two
histories before the edit, and checks six more openings. The first
audit caught incorrect attribution when a payer remembered a repayment
as income. The two parties now record different keys. [A smaller
test](memory.boy) checks the separation of buyer, seller and bystander.

## What a person knows

[Notes](../../../examples/estuary/notes.boy) takes two dates. A price
effective on Monday can be learned on Wednesday. Ask for Monday's
price as known on Tuesday, then as known on Friday. Stored observations
are append-only and distinguish direct evidence from reports. A zero
value can end a claim without deleting the event that established it.
The same code handles [late price updates](quotes.boy) and [corrected
instrument readings](instruments.boy).

A person owns a separate book. The application enforces these views.
Code with a reference to another book can still read it. Personal
decisions do not consume the observer stream. This is a finite offline
simulation using hand-authored rules. Exchanges of news convey a
specific statement about past action. The simulation does not interpret
free-form language or establish that its behaviors match those of people.
