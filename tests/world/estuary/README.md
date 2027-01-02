# Estuary

Forty people share nine places. Each has a home, a purse, a private
notebook and a turn. They travel, eat, work, offer terms, refuse proposals,
teach, trade on credit and vote. No external services participate.

```sh
make -s kit
build/goodboy release build/estuary examples/estuary/run.boy
build/estuary 37 224 0 2 > build/lives.log
build/estuary 37 224 0 2 50 1 2 2107 > build/without.log
sh tests/world/estuary/check.sh
python3 -B tests/world/estuary/transfer.py
```

Arguments are seed, ticks (eight per day), policy flags and output detail.
Use 0 for final state, 1 for events and nightly states or 2 for every tick.
For each intervention append a tick, kind, target and value. Kind 0 closes a
site for that many ticks. Kind 1 hides a receipt for one observer. Kind 2
invites someone to a destination. Kind 3 posts a request for food. Time starts
at 1 and rows at 0. Invited residents can stop to eat or rest.

Kind 4 changes how one resident decides for a fixed interval. Use
`1000 * mask + ticks` to flip selected bits relative to the shared
policy. A later instruction replaces that resident's earlier one. Zero
ticks restores the shared policy. Bits 1, 2, 8 and 16 suppress reliance
on private transaction memories, oven postings, in-kind repayment offers
and extra travel to cook, respectively. Bit 32 raises the priority of
settling debts. Bit 4 controls the public vote and cannot be changed
for one person.

## One step to the oven

Away from a working oven a fish yields one meal. At the oven it yields
three or four. When very hungry the first policy cooked on the spot.
In opening 4, giving urgent priority to settling debt in goods produced a
run with no one in the fields by the end. Everyone finished hungry. Keeping
that urgency but letting hungry people travel one step to an open oven
changed 1,013 meals to 1,722. The number of person-ticks at high hunger
fell from 4,404 to 80. Compare flags 48 and 32. Continuing an earlier
route through a fork added no aggregate benefit to this rule on the six
development openings.

The default policy also [limits in-kind offers](../../../examples/estuary/tender.boy)
to surplus stock and gives them lower priority. Goods can cover part of
a tab. A creditor can turn down what the debtor offers. The original
due date survives partial payment. No coins are created. A baker can
[post a paid shift](../../../examples/estuary/orders.boy) when a nearby
seller still offers cheap meals. An applicant can be rejected if demand,
materials, cash or trust changed. Every four days a [ferry proposal](../../../examples/estuary/civic.boy)
can commit real wood. The supplier sits out the ballot. Ten votes and a
strict majority are required. The public account must pay for a free day
or return the deposit. The preferences of abstainers are unknown.

## An exceptional catch

In opening 352478955, resident 7 catches a fish on tick 18. The next
turn is the first different action between the two cooking policies.
These four runs start from identical inventories and have identical
resident frames through tick 18.

| Last arguments after `352478955 224` | Policy | Meals | Very hungry person-ticks |
| --- | --- | ---: | ---: |
| `16 2` | Cook here | 1,089 | 4,050 |
| `16 2 19 4 7 16001` | Let resident 7 walk to the oven this turn | 1,559 | 1,229 |
| `16 2 19 4 7 16206` | Keep this exception for resident 7 | 1,080 | 3,917 |
| `0 2` | Everyone considers the oven from the start | 1,725 | 71 |

The middle two runs have identical resident frames through tick 34.
On tick 35 the first cooks locally while the second walks. Every person
eats more with the single exception than with the lasting one. Against
the original run, 39 eat more but resident 8 falls from 40 to 37 meals
and spends 36 ticks very hungry instead of five. This is an extreme
case selected **after** the transfer experiment, with no new estimate
of how commonly a single decision has such an effect.

## Transfer

The policy and scoring protocol were fixed before inspecting these
[32 separately prepared openings](weather.py). Each arm used the same
starting inventory and external events for 224 ticks. The independent
[replay](replay.py) reconstructs inventories, movement, treasury, debts,
work terms, receipts and voting from events. The [panel](transfer.tsv)
includes six development openings, separately labeled, and nine policy
settings per opening. The table below excludes development. High hunger
is measured before the person acts, at a reading of at least ten.

| Flags | Change | Meals | High-hunger ticks | Worst individual | People affected | Unpaid principal | Paid shifts |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | All enabled | 55,263 | 2,351 | 47 | 531 | 9,188 | 784 |
| 30 | Earlier policy | 53,193 | 11,354 | 182 | 592 | 14,664 | 283 |
| 1 | Ignore private recall | 53,696 | 18,128 | 134 | 778 | 7,041 | 942 |
| 2 | No oven shifts | 55,288 | 2,316 | 52 | 555 | 9,621 | 279 |
| 4 | No council | 55,290 | 2,315 | 52 | 547 | 9,316 | 780 |
| 8 | No in-kind offers | 55,209 | 2,389 | 45 | 547 | 10,226 | 823 |
| 16 | Cook immediately when hungry | 53,558 | 9,584 | 171 | 575 | 12,724 | 744 |
| 32 | Urgent settlement | 55,201 | 2,704 | 55 | 549 | 7,850 | 793 |
| 48 | Urgent and immediate | 54,125 | 5,010 | 175 | 556 | 11,565 | 778 |

The primary comparison was 0 against 30. All 32 towns ate more. High
hunger fell in 24 and rose in eight. Openings w02 and w27 account for
most of the improvement. Of 1,280 people, 661 ate more and 99 ate less.
418 spent less time very hungry and 264 spent more. The last four
columns of the panel count these individual differences for 0 relative
to each row, except flag 48 which uses 32. Turning off oven shifts
or the council slightly raised total meals. Neither is justified by a
universal welfare claim. These are outcomes in a particular artificial
economy, not estimates of human behavior.

## Evidence and perspective

At tick 50 in opening 37, a seller extends credit based on repayment
2107. Hiding that one receipt from person 2 changes acceptance to refusal.
Buyer 3 eventually eats 42 times instead of 41, yet spends eight ticks
very hungry instead of five. A favorable last reading can mask a difficult
week. [A small test](memory.boy) also checks that the debtor, the creditor
and a bystander have different evidence.

The [notebook](../../../stdlib/notes.boy) separates effective and arrival
dates, reports and direct observation. Personal code chooses what to show.
A handle to another book still grants access. The same implementation
handles [price updates](quotes.boy) and [corrected readings](instruments.boy).
Conversations transmit topics and specific past reports, without free-form
language. The simulator does not learn its decision rules during a run.
