# Turning an exclusion into a question

[The searcher](../../../../examples/refute.boy) sees anonymous binary
inputs on a ring. A [host](../../../../examples/delta_trials.boy) maps
these inputs to resource endowments and returns two responses. An
opening analysis reports which residents might still acquire a skill.
A 96-day run reports who actually learns and when. Only the latter can
witness an incorrect prediction that someone will never learn.

From a blank probe, six single switches and one joint probe the searcher
hypothesizes that the effects of a switch translate around the ring and
combine by union. It finds eight relative addresses that matter. These
assumptions and the choice of learning a skill as the observable are
supplied. The program chooses the addresses, sample densities, actor
and eventual distinguishing edit without a table of town roles.

Allow eight attempts per search. Vary the density of inputs with no
individual effect while keeping informative columns sparse. Compare
that policy with a different random density per column, a quarter
chance for every bit, and a fair coin. The same twelve fresh offsets
are used for all modes. Each cell gives successful searches out of
twelve and the total 96-day simulations before reduction.

| Extensions | Guided | Mixed | Quarter | Half |
| ---: | ---: | ---: | ---: | ---: |
| 180 | 10 / 53 | 6 / 68 | 10 / 54 | 5 / 77 |
| 4,096 | 11 / 44 | 10 / 50 | 6 / 71 | 4 / 85 |

These are [repeated searches](questions.in) on one world. They give
little reason to prefer guided search over a quarter chance at 180.
There are two distinct ways to cut down a successful experiment.

* `shrink` removes switches while preserving **some** contradiction.
  The affected person may change. On offset zero, 60 switches reduce
  to three in 47 simulations at limit 180. Only a farm and two coins at
  19, plus an oven at 15, remain. Person 19 learns on day 18. Turning
  off the retry removes the finding. Moving just the coins to the oven
  makes learning occur on day 34 at both limits, with or without retry.
* `split` fixes the actor and every switch the hypothesis uses. Remove
  the other switches, check that the outcome differs, then keep two
  prefixes with opposite outcomes and halve the interval. No monotonicity
  is required. A one-bit boundary need not have a small background. The
  first pair at 180 loses its difference at 4,096. The pair selected at
  4,096 also separates at 180.

[An independent check](minimum.py) evaluates all 28,921 openings with
at most two switches. Of 1,156,840 actor queries, 1,081,160 forecast
exclusions. None can be refuted. An excluded resident has no other
field in reach and can earn shifts only by delivery. That requires an
oven, some money and a source of grain, three distinct switches. The
lower bound also follows from the native zero proofs on all these
openings. The proof assumes these rules and no edits after setup.

## Same forecast, different skills

Trial 3 changes only bit 210. Resident 35 starts with two coins in B and
none in A. IDs are zero-based. Both forecasts have zeros only at 13, 14
and 28. A one means skill was not ruled out. **38 never acts in A and
learns on day 26 in B.**

38 cannot work its own field and has no neighboring field. Its only
source of shifts is `Deliver`. The only nearby ovens are 34 and 2.
38 has no loaves to sell, so only a grain order can create
`regular(oven,38)`. An order gives 38 money and **no shift**. A delivery
uses one such relationship unit, a grain from 38 and two coins from an
oven with zero grain. Two shifts buy skill.

## Where the paths separate

* **A.** The three splits at 38 on days 1–2 are by 35, 36, 35. The workers
  get the shifts. On day 10, 31 orders grain from 35. With the proceeds
  35 buys bread from 34 and 31 on days 11 and 12. Oven 34 gets only one
  coin, as does 2 from 0 on day 9. Both spend theirs on day 17. Neither
  ever orders from 38 during the 96 days.
* **B, days 1–5.** 35 proposes buying from 32. After 31 buys and 32 eats
  the last loaf, the actual seller on retry is **34** (revision 36).
  35 buys from 34 again on day 5, bringing 34 to two coins. The split
  workers are 36, 37, 36. Both towns have three grain at 38 by day 2.
* **Days 6–18.** 34 orders from 36 twice, on days 6 and 14, then from 37
  on day 18. Bread sales to 36 and 31 on days 7 and 13 fund the second
  order. Sales to 36 and 32 on days 16 and 17 fund the third. Here 35
  has no split grain for 31. On day 10, 31 finds no plan. On day 11,
  27 bakes before 31 can order its grain. On day 13, 31 buys from 34.
* **Days 19–21.** 27 bakes before 30 can order from it. On retry 30
  buys 34's grain. That invalidates 34's bake and funds its first order
  from 38 (revisions 259–261). Day 20 repeats the chain when 29 orders
  from 30, then 30 from 34, then 34 from 38. Also on day 20, 2 earns
  two coins reaping at 38 and spends them ordering from 38 on day 21.

## Five orders and two deliveries

The five orders to 38 before learning come from **34, 34, 2, 34, 2**
on days **19, 20, 21, 23, 24**. By day 96, 34 has ordered 17 times and
2 has ordered 21 times.

| Day | 38 proposes | What happens before and on retry |
|---|---|---|
| 22 | Buy from 34 | 5 bought 2's grain on day 21. Orders between 2 and 4 leave 2 with zero grain and two coins. 35 reaps away 38's coins. 38 delivers to 2 for shift 1. |
| 23 | Deliver to 34 | 34 orders from 38 first, filling its grain and spending both coins. 38 buys from 2. |
| 24 | Buy from 2 | 0 takes the last loaf at 2. Oven 2 orders from 38 and 34 bakes. 38 buys from 34. |
| 25 | Buy from 34 | 1 reaps away 38's coins. After 34 eats, 35 buys its last loaf, raising 34 to two coins. 38 delivers to 34 for shift 2. Its plan's goal is Buy. |
| 26 | Buy from 2 | 0 reaps away 38's two coins. 38 retries and spends both shifts on Learn (revision 383). |

## Change only the schedule in B

The named actor sleeps on the listed days. The earlier trace is checked
for equality. No trades are forced.

| Actor | Days asleep | Observed change | 38 learns |
|---|---|---|---|
| 35 | 1 | First sale goes to 31 on day 2. No orders reach 38. | Absent through 96 |
| 35 | 5 | Second sale still goes to 34 on day 6. | 35 |
| 35 | 5–6 | Second sale goes to 33 on day 7. On day 13, 31 buys 34's last loaf and 34 immediately spends one coin buying from 30. No orders reach 38. | Absent through 96 |
| 34 | 19 | First order reaches 38 on day 20. Deliveries move to days 32 and 39. | 40 |
| 34 | 23 | Without the competing order, 38 delivers to 34 on day 23. | 25 |
| 0 | 26 | With both shifts already earned, 38 buys on days 26 and 27. | 28 |

## Reproduce

Run from the repository root with the native kit built.

```sh
d=tests/world/group/counterexample
python3 -B "$d/replay.py" .
python3 -B "$d/replay.py" . --raw 1 23 34
python3 -B "$d/check.py" build/goodboy --full
python3 -B "$d/minimum.py" build/goodboy | diff -u "$d/minimum.in" -
```

The first command checks [paired evidence](evidence.in) and [selected
decisions](trace.tsv) in ten serial futures. The second prints a full
journal for arm 1 with actor 34 asleep on day 23. Supply arm 0 or 1 and
any day/actor pairs. [The fixture](pair.in) omits the extra bit.

The runner changes only the search limit in [Delta Union](../../../../examples/delta_union.boy) to 4,096. [The observer](trace.boy)
probes entry plans on a scratch turn and reads commits after `settle`.
Each day must have zero clips, capacity failures and agenda errors.
Both primary runs also match every first-skill day from the unchanged
[trial runner](../../../../examples/delta_trials.boy) using `live(x,true)`.

[The formatter](replay.py) selects rows after execution. A missing
revision means no commit. The stale cell is the first touched cell
changed earlier that day, paired with its latest preceding revision.
The TSV shows actual writes and the final plan's goal and length.
Hashes cover complete native output.
