# What did choosing an experiment add?

Run the following from the repository root. The final check runs 512 native
interventions sequentially and writes one CSV row per site pair. It runs
outside the default test suite.

```sh
make -s -j1
python3 -B tests/world/group/ceiling.py build/goodboy
python3 -B tests/world/group/filters.py build/goodboy
python3 -B tests/world/group/ambiguity.py build/goodboy
python3 -B tests/world/group/positions.py build/goodboy
```

## A bound on what each tap can see

For a single input column, a tap's opening bit and the distance to its
nearest other source determine all of its self and neighborhood tests. On
the 1,771 held-out layouts, group the 28,336 tap observations by this
signature. Any classifier that only sees this signature and makes no false
silence claims must abstain on every group that contains a firing tap.
Counting the dark-only groups gives a tight upper bound on this finite set.

| Available information at one tap | Dark taps that can be identified without error |
| --- | ---: |
| Own bit and nearest other source | 3,260 / 5,384 |
| Also count all other sources within three places | 3,988 / 5,384 |
| Instead record separate counts at distances one, two and three | 5,384 / 5,384 |

The native single-leader intervention attains the first bound. The other
bounds use the answers after evaluation. They quantify lost information.
They are not scores achieved by training a learner. They do not constrain
methods that use other taps or inspect the whole layout.

Tap 5 stays dark with sources at 0, 1, 4, 6 and fires if source 6 moves
to 7. Both held-out examples have the same local bit, nearest distance and
total number of nearby sources. In the first case two pulses arrive at
once. In the second they arrive on different ticks. All 2,124 missed
silences have nearby sources, with 2,076 involving two and 48 involving four.

## A control for choosing where to intervene

Hold the seed-1 opening and the choice of the field and grain columns fixed.
There are eight occupied sources and 32 empty destinations. Use the same
two trials per pair, one edit to each column separately, and refit on the
opening and both complete 96-day outcomes. A contrast is an original owner
outside both endpoints who learns only when the field moves.

Of the 256 pairs, 240 make the absence of another field within four places
the unique top forecast. The other 16 tie at radii three and four. All pairs
show at least one contrast and 192 show two. The program chooses 0 to 7
and gets two. The first legal edit, 0 to 1, gets one and the same unique
forecast. This census does not evaluate the choice of columns, the cost of
ranking moves or the effect of those choices on other towns.


## A new observation learned from raw bits

[Filters](../../../examples/filters.boy) accepts a count, that many binary
rows with a final event bit, then any number of unlabeled rows. A 1 in the
forecast means absence. The [driver](filters.py) rotates each whole input
to start at the tap under study. This assumes that the same mechanism
works at every position. It supplies no distances or pairings.

For each column, collect the values present in examples of absence.
Select the test that rejects the most still-conflicting events. Once all
single columns fail, try ordered observations of two columns. Learn a
four-bit membership table from the same absence rows. Stop without a
forecast if no test can remove another conflict. This is a greedy search
over conjunctions of unary and binary constraints. Neither the allowed
arity nor the search rule was learned.

Training uses 49 layouts, the opening and all 48 single moves. The earlier
radius model has the same training data here. The signal task was already
known when the new representation was designed. The learner was fixed
before collecting the new scores.

| Columns selected | Allowed pairs | Conflicts removed |
| --- | --- | ---: |
| 1 and 15 | 00, 11 | 344 |
| 3 and 13 | 00, 11 | 160 |
| 2 and 14 | 00, 11 | 96 |

Single columns alone eliminate none of the 600 conflicts. The learned
pairs identify all 5,384 silences on the 1,771 other four-source layouts,
with no false claims. With the alternative latch, six single columns
suffice and both approaches identify all 3,260 silences. The checker also
compares predictions for all 65,536 relative inputs with an independent
distance-indexed calculation for each latch. This verifies the learned
predictions on rings of 16 positions only.

An independent [well placement task](wells.py) asks which vacant plots can
host one of two wells in a minimum-walk assignment of four homes. The same
learner stops with 201 conflicting event rows on the 45 training layouts.
It issues no forecasts on the 1,320 remaining layouts. Of these, 630 are
rotations of training layouts. The other 690 form 46 new rotation classes.
A three-bit parity
control also defeats the representation.

## Limits of local town observations

The [ambiguity test](ambiguity.py) compares moving the field at 0 to
18 or to 6. Row 32 sees identical self bits and the same multiset of
complete six-bit rows at every distance. Both runs end with 28 skilled
people. Row 32 learns only in the second. A local description that
forgets orientation cannot predict everyone's exact outcome in these
runs. This leaves the narrower four-place proof of exclusion intact.

## Can the pulse learner recover the town rule?

Run `python3 -B tests/world/group/channels.py build/goodboy`. The same
[learner](../../../examples/filters.boy) receives 240 bits at a time.
For each of six switches, the driver supplies the whole 40-place ring
starting at the person being queried. It supplies no distances or names.
The question is whether the native rule analysis proves the skill cell
stays zero. An open result counts as open regardless of what eventually
happens on day 96.

The [probe](channels.boy) starts from empty holdings and switches on
each input separately at one position. Positive coin and loaf mean two
units, the other switches one. Compare all switches together with the
union of the separate responses. If they disagree, try all 15 pairs at
the same position. These synthetic worlds test the analyzer. They are
outside the ordinary distribution of starting holdings.

On the original rules it selects positions 41–44 and 76–79. Decoding
afterward, these are the four field positions on either side. At radius
five it adds 45 and 75. With the split harvest removed it selects eight
pairs of field and coin bits at matching positions. The probe designs,
channel mapping, rotation and class of tests were supplied. The learner
chooses which bits to read and which combinations to keep.

| Rules | Probes | Unsupported claims before joint test | After joint test | Missed proofs |
| --- | ---: | ---: | ---: | ---: |
| Original | 8 | 0 | 0 | 0 |
| Radius five | 8 | 0 | 0 | 0 |
| No split harvest | 23 | 763 | 398 | 0 |
| Repeat orders | 8 | 43 | 43 | 0 |

Each score counts 960 row queries across the same 24 additional synthetic
layouts. Each layout mixes inputs at multiple positions. A separate four
layouts also show both failures, with 61 and 11 unsupported claims after
the joint test. These are disagreements with the analyzer. They need
not all correspond to eventual skill acquisition. In particular, testing
all switches at one place cannot expose every dependency between two
different places. These predictions never substitute for a proof.

The [delivery replay](delivery_witness.md) traces the 43 unsupported
exclusions through 96 days under two schedules. It also checks the minimum
number of switches needed to distinguish two sets of opening responses.
