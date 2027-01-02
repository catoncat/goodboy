# Six dancers

Pair A, B, C on the left with D, E, F on the right. Each person performs exactly once. Three lead and three follow. A leads, leaving ten possible casts for the other two leads.

Each command group orders pairs AD, AE, AF, BD, BE, BF, CD, CE, CF. Both partners must still be waiting.

- `try-XY` costs T ticks, leaves both waiting and returns `ready` for complementary roles or `clash` otherwise. On `open` all pairs can try. On `solo` a trial requires A, the only dancer with a monitor.
- `duet-XY` costs one tick, requires complementary roles and retires both dancers. Rejected performances cannot be used as probes.
- `mirror-XY` costs R ticks, allows any cross-side pair regardless of role and retires both dancers.

Only trials return information. Guarantee completion within D ticks, minimize worst-case trials, then prefer lower IDs. `cases.tsv` columns are D, T, R and stage. Set `d` to this directory from the repository root.

```sh
tmp=$(mktemp -d)
build/goodboy plan "$tmp/dance.boy" "$d/model.boy" -- 13 1 5 solo
build/goodboy controller "$tmp/dance" "$d/model.boy"
printf 'clash\nready\n' | "$tmp/dance" 13 1 5 solo
unlink "$tmp/dance.boy"
unlink "$tmp/dance"
rmdir "$tmp"
```

## Independent check

Move trials before all performances on each path. Performances reveal nothing, both partners are still present earlier, and costs and replies stay unchanged. Enumerate all six matchings for each set of candidate casts. A pair costs one tick if always complementary, otherwise R. With another trial available, split casts by reply and compare T plus the slower recursive branch against the fastest direct performance. Skip constant replies.

Minimum guaranteed duration by trial limit follows. Two trials suffice for three ordinary duets on the open stage. A third distinct solo trial cannot improve the worst case.

| T | R | Stage | 0 | 1 | 2 | 3 |
|---:|---:|---|---:|---:|---:|---:|
| 1 | 3 | open | 9 | 9 | 5 | 5 |
| 1 | 3 | solo | 9 | 9 | 9 | 9 |
| 2 | 4 | open | 12 | 12 | 7 | 7 |
| 2 | 4 | solo | 12 | 12 | 12 | 12 |
| 1 | 5 | open | 15 | 15 | 5 | 5 |
| 1 | 5 | solo | 15 | 15 | 13 | 13 |

Of 38 baseline cases, 17 exited 3 without a guarantee. Among 21 feasible cases, 15 needed at most two trials in the worst case and 6 needed none. All 210 cast replays were legal and timely. For D=13, T=1, R=5, both stage variants also compiled separately and matched controllers at every reply prefix. This assumes fixed roles, accurate trials and fixed durations.
