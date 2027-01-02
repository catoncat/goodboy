# Repairing five transport boxes at cold storage

From the toolchain root set `D` to this directory.

```sh
sh "$D/check.sh" --oracle
sh "$D/check.sh"
sh "$D/check.sh" --plans
```

The second command compiles one controller. The third runs plan and release per case and executes products through interactive pipes. Alternatively set `GOODBOY` to an absolute path. For one case use

```sh
build/goodboy plan "$D/example.boy" "$D/model.boy" -- 14 1 0
```

## Rules

Exactly two seals are broken. Repair both in all ten possible starts, intervening at most once per box.

- Replacing a shell costs 3 on any box. Resealing costs 1 and requires damage. Neither gives feedback.
- A one-tick query counts damaged boxes in a sensor's arrival snapshot. Later repairs never change replies.
- Panel 0 covers individual boxes, 1 adjacent ring pairs, 2 pairs with box 0 plus a total, 3 totals only. Each has five sensors.

Headerless `cases.tsv` gives ID, minimum worst-case reads (−1 for no guarantee), deadline, panel and wiring. Pass only the last three, withholding actual damage. Two wirings alter action order, labels, signals and start order. Equivalent optima are allowed.

## Independent derivation

All repairs can move to the end of each branch with unchanged order and cost. Snapshots ignore repairs and queries leave repair legality unchanged. Copy early decisions into later branches without duplicating work on one path. Only candidate damage sets W matter.

Without queries reseal every box in the intersection of W. Replace the shell for every other box in the union, since it may need repair but resealing could be illegal. This cost is attainable. With more questions compare blind cost with one plus the slowest surviving reply branch for each informative sensor. Repeated readings never help, so five questions suffice.

| Panel | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 15 | 14 | 12 | 10 | 6 | 6 |
| 1 | 15 | 15 | 14 | 10 | 6 | 6 |
| 2 | 15 | 15 | 15 | 5 | 5 | 5 |
| 3 | 15 | 15 | 15 | 15 | 15 | 15 |

At deadline 14 panel 2 gains nothing from one or two questions but a third cuts the guarantee from 15 to 5. Panel 3 tests whether sensor count is mistaken for information.

## Coverage

The judge models damage as sets and interprets actions via external wiring. Send a true reply only after `ask`. Check time, legality, consistency of visible histories, all required repairs and the optimal worst-case count. For infeasible cases `plan` must exit 3 without a file and `controller` must exit 3 without acting. Each mode covers 20 cases, 160 feasible starts and 4 infeasible cases. Renumbering preserves structure.
