# Estuary

Forty people share nine places. Each has a home, a purse, a private
notebook and a turn. They travel, eat, work, offer terms, refuse proposals,
teach, trade on credit and vote. No external services participate.

```sh
make -s kit
build/goodboy release build/estuary examples/estuary/run.boy
build/estuary 37 224 64 2 > build/lives.log
build/estuary 37 224 64 2 50 1 2 2107 > build/without.log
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

## Remembering an invitation

The program can pay for a [nearer room](../../../examples/estuary/houses.boy),
deliver [requests](../../../examples/estuary/appeals.boy) and make plans for
[supper](../../../examples/estuary/supper.boy). A temporary stay changes
where rest is most effective. It does not move a body or transfer title.
A letter takes time to reach a board and can go unread. A reader leaves
with a copy. Only on arrival can they check if the author is still there
and still wants help. A conversation can lead to an invitation for the
following evening. A guest can decline. People can miss the appointment
or arrive without food.

For a paired example, use opening 37 with only these three channels active.

```sh
build/estuary 37 224 4294966272 2 > build/supper.log
build/estuary 37 224 4294966272 2 79 1 22 3032 > build/missed.log
```

On tick 66 resident 22 talks with 15 at the ovens. On tick 67 they agree
to meet the next evening. Resident 22 is denied a room, travels via the
docks and buys one meal. On tick 79 resident 15 sits down first. The host
brings the only bowl and the guest eats it. Mask receipt 3032 for the
host on that tick and the host eats alone. By the end of the run the
guest ate 45 meals instead of 46. Total meals did not change, while
very hungry person-ticks rose from 46 to 56. Masking it for resident 3
left both town totals unchanged.

| Opening 37, 224 ticks | Meals | Very hungry person-ticks | Shared tables | Letters opened | Stays |
| --- | ---: | ---: | ---: | ---: | ---: |
| All three channels | 1,731 | 46 | 17 | 45 | 27 |
| No letters | 1,736 | 85 | 18 | 0 | 30 |
| No lodging | 1,732 | 48 | 20 | 22 | 0 |
| No supper plans | 1,730 | 83 | 0 | 56 | 32 |
| None | 1,730 | 74 | 0 | 0 | 0 |

These are development runs, not estimates for other openings. Of 182
invitations, 82 were accepted and 17 led to a shared table. Only seven
of those tables had a single portion, which goes to the guest. The
[replay](replay.py) checks the guest's meal separately from the host's
inventory. The [room and mail checks](doors.py) trace rights to a bed,
fees, delays, evidence and handoffs. The policy also has limits. A
volunteer can give up or arrive too late. The town records physical
presence and topics, without interpreting free-form text.

Bit 64 omits all additional channels for the market controls. Bits
128, 256 and 512 individually omit letters, rooms and supper. The
example above sets all bits above 512 to isolate this group. Mode 0
runs all current mechanisms. A rule affecting automatic choices leaves
explicit player requests available unless the underlying activity is
disabled.

## A meal for later

A buyer can leave money for a cook to deliver one meal to the market.
The cook can pass, accept or raise a one-coin offer to two. The buyer
must approve a raise. The counter reserves the deposited money even
during a council vote. A cook has to travel there with food and a buyer
must collect it. A late pickup discards the stale meal and returns the
deposit. An expired deal also releases the money. The last two fields of
`T` count reserved coins and meals on the counter.

```sh
build/estuary 2753099533 224 0 2 > build/order.log
build/estuary 2753099533 224 0 2 2 5 21 30090001 > build/bid.log
cmp build/order.log build/bid.log
build/estuary 2753099533 224 0 2 2 5 21 1000001 > build/walk.log
```

In the first two runs resident 21 orders from 9 on the first morning.
Receipts 62, 130, 252 and 264 link the bid, agreement, delivery and pickup.
The third run changes only receipt 62 to a walk. After four weeks resident
2 has eaten 45 meals instead of 41, resident 14 has eaten 43 instead of
45 and the buyer has eaten 42 instead of 43. These are outcomes of this
opening. Nobody has advance knowledge of them.

[Travel decisions](../../../examples/estuary/schedule.boy) allow a routine
to continue if there is still time to arrive and rest. Flag 1024 disables
orders. Flag 2048 keeps direct travel and the earlier bidding policy for
comparison. In that run the same buyer spends 22 ticks very hungry, compared
with zero in both runs above. This control changes several decisions at once.

## Making a choice

Request a menu at the instant a resident acts. Each line starting with
`M` contains a code, proposed action, peer, item, quantity, price, source
and detail. Use the code in a separate run of the same prefix. Listing
the menu does not commit an action or reveal the other party's answer.

```sh
build/estuary 7 1 0 0 1 6 39 0
build/estuary 7 2 0 2 1 5 39 1000003
```

Kind 6 asks for the current menu. Kind 5 submits one code. On opening
7, resident 39 normally eats. The second command takes one step toward
the ovens instead. Earlier actors have already acted. Autonomy resumes at
the next turn. A stale choice gives a `Refused` receipt without substituting
a different action. A permitted proposal can still be declined by its
recipient. Waiting spends a turn without the recovery that resting provides.

Ordinary choices encode `operation * 1000000 + peer * 10000 + argument`. For example,
operation 7 gives a meal, 8 asks for a cash loan, 9 pays an outstanding
balance, and 21 asks for credit on a meal. An accepted loan transfers the
lender's money and opens a tab with the same terms as a food debt. The
borrower can repay from a distance or propose goods in person.

An order starts with operation 30. For subsequent replies treat the menu
code as opaque. An extra final number on `M` identifies the offer alongside
that code. Submit both `tick 5 resident code` and `tick 7 resident stamp`.
For example, changing the price can leave the receipt number unchanged.
Reusing an agreement in that case fails. [Reply tests](test_offers.py)
cover that substitution, and the [independent ledger](orders.py) checks
both words against the turn, deadlines, parties and deposits.

The [25 independently specified forks](forks.json) exposed two mistakes
in the first implementation. Two waits were treated as rest and a cash
request was treated as a short bid on food. That first run satisfied 22
cases. All 25 now serve as regression tests. The [checker](turns.py)
also executes 82 listed choices across three turns and checks the order
of receipts. In opening 27, hiding the lender's memory of a donated meal
changes the decision on a two-coin loan but leaves the borrower's whole
menu unchanged. Closing a field before a shift prevents both the offer
and the application.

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

These market-only comparisons use bit 64 in all arms. The table records
the remaining flags. The policy and scoring protocol were fixed before inspecting these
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
