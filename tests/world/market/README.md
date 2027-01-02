# Two decisions in a local market

A worker can take either of two shifts paying two coins. The skilled
shift adds two units of grain to the farm and the ordinary shift adds
one. A full store closes both opportunities. A buyer can also decide
which seller receives the next coin. What happens if these choices
depend on the other party's visible balance?

The candidate in [delta_flow.boy](../../../examples/delta_flow.boy)
changes two projected costs in [Delta Union](../../../examples/delta_union.boy).
A purchase costs one search unit plus the seller's balance. A skilled
shift costs one plus the number of complete pairs of wages the farm
can pay. This affects competition between plans, including plans for
different goals. Prices, wages, permissions, yields and clocks stay
fixed. Both variants assume public balances, standing permission to
trade and no travel time.

## Evaluation plan

Freeze the candidate before inspecting the independently written layout
generator. Compare each opening against the unchanged Union policy,
against each cost alone, and against the combined policy. Always give
both sides the same initial state, daily edits and planning budget.
Each replay lasts 96 days with 40 people and at most one retry on a stale
proposal. Reconstruct every accepted transfer in a separate ledger.

* The primary outcome is the sum of missed meals still outstanding at
  each dusk, over people and days. Each person has one more meal due on
  days 1, 5, 9 and so on. An unpaid meal contributes one point per day
  until eaten. Lower is better.
* Also report completed meals, days fully caught up, people who received
  at most half of their 24 meals, individual gains and losses, outstanding
  debts, learned skills, search extensions and clipped searches. Compare
  changes within each layout, without pooling the two test families.
* Use the six development layouts for iteration. Test the regular grid
  on 24 new seeds, numbered from zero with seed 314159 + 104729 k,
  bakery offset 1 + k mod 4, credit enabled for the first two in each
  block of four. In odd trials close field 5 (k mod 8) on days 25–31.
* Run all 24 independently supplied layouts in order with credit enabled.
  Preserve the supplied edits. Repeat both test sets at 4,096 rather
  than 180 extensions per search to test sensitivity to clipping.

The choice was made after five rounds of development. It favored fewer
people with a severe shortfall and lower debt over maximizing the total
meals on the six familiar layouts. No online model participates in a run.

## Results

The fixed order starts at the same address every day. The independent
set has 16 distinct layouts across four types of economy. Four layouts
are repeated with either the central field or the oven unavailable on
days 37–48. These are matched perturbations, not independent samples.

| Set | Limit | Backlog, before → after | Meals, before → after | Improved layouts | People gaining / losing meals | Extra search |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Regular | 180 | 221,441 → 124,239 | 17,672 → 19,567 | 24/24 | 418 / 145 | 30.1% |
| Independent | 180 | 263,167 → 145,109 | 16,059 → 19,725 | 24/24 | 561 / 91 | 19.7% |
| Regular | 4,096 | 151,488 → 107,499 | 18,658 → 19,866 | 23/24 | 361 / 150 | 41.9% |
| Independent | 4,096 | 272,932 → 149,318 | 15,719 → 19,645 | 24/24 | 569 / 75 | 28.1% |

Improvement means a smaller backlog. Search counts attempted extensions.
At limit 180 the combined rule left 655 debts in the independent set.
Changing just the shift cost left 578 and changing just the purchase
cost left 1,066. Neither alone reduced the backlog as much as the pair.
The largest individual loss there was 17 meals. At limit 4,096 no search
was clipped, yet regular case 19 regressed from 7,726 to 8,315. A town
total cannot guarantee a good outcome for any particular resident.

## Reproduce

Run from the repository root with the native kit built. The short smoke
test compares selected replays with [the paired records](paired.tsv).
The full comparison rebuilds and audits 432 town histories.

```sh
cd tests/world/market
python3 -B layout_check.py
python3 -B study.py ../../../build/goodboy --smoke
python3 -B study.py ../../../build/goodboy | diff -u paired.tsv -
python3 -B study.py --summary < paired.tsv
python3 -B study.py ../../../build/goodboy --probes | python3 -B study.py --summary
```

[Development probes](variants.py) include discarded rules. On the six
development openings a purchase cost alone raised the number of fully
fed person-days from 9,117 to 11,493 but lost one meal and added 18
debts. Extending the preference to grain orders gained 69 meals over
baseline. Adding the shift rule raised the gain to 368. Removing the
order preference raised it to 458. An alternative using the farm's grain
instead of its payroll gained 493 but brought debt back up to baseline
and clipped 14,172 searches against 10,486 for the selected rule.

## Does the first address matter?

In a follow-up, rotate the pending intents by one place after each
day. IDs, neighborhoods, initial endowments and the first day's order
stay fixed. The ledger checks the actual order on every later day.
At 180 extensions, the paired costs lowered the backlog on every
regular layout (210,048 → 125,815) and every independent layout
(260,528 → 136,658). Individual losses persisted. Of the 960 people
across the independent layouts, 591 ate more meals and 89 ate fewer.
At 4,096 the sign of the effect on regular case 19 changed. The
[rotating runs](rotated.tsv) are a sensitivity check on the same data.

```sh
cd tests/world/market
python3 -B study.py ../../../build/goodboy --rotate 1 | diff -u rotated.tsv -
python3 -B study.py --summary < rotated.tsv
```
