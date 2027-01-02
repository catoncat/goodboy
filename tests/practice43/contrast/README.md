# Does experience change which branch is checked first?

This development diagnostic isolates reply-branch order. Both rules share three headerless TSV files with three arguments per row. From the repository root set `d` to this directory.

```sh
tmp=$(mktemp -d)
build/goodboy controller "$tmp/run" "$d/model.boy"
printf 'blue\n' | "$tmp/run" 6 0 0
"$tmp/run" 6 1 0 || test "$?" = 3
unlink "$tmp/run"
rmdir "$tmp"
```

## Rules

Start with one `scan` reporting a color, then use only `advance` at one tick per step. Both routes allow the first two steps. A broken route blocks step three. A guarantee covers every start, so finding one broken route rules it out. Search order cannot affect the color.

| Rule file | Route A | Route B | Deadline |
|---|---|---|---|
| `model.boy` | Two-tick scan | One-tick scan | Distance plus two |
| `width.boy` | Two possible distances after scan | One possible distance after scan | Distance plus one |

All width scans take one tick. Route A's distances differ by one step and the earlier arrival can wait. Success in either model requires one question, the given number of `do advance` actions after any legal reply, then `done`. A broken branch requires exit 3 with empty stdout.

## Inputs

- Distance 4 through 62. Train on 5 and 7, test on 6 and 11.
- Fault 1 blocks A, 2 blocks B, 0 leaves both open. Use only general branch features and training outcomes, without access to this flag or hidden model state.
- Field three ranges from 0 through 7. Its three low bits swap initial-group order, action IDs and color names respectively. Every distance and fault covers all eight permutations.
- `trainA.tsv` and `trainB.tsv` have 16 rows each, differing only in fault. Start both from empty memory. Freeze each and run all 48 rows of `cases.tsv`, group by fault and prohibit test updates.

## Predictions

Only the default column was measured. The others predict the effect of changing branch order alone. Both models have identical node counts including root and successful leaves. Each row covers 16 cases per column.

| Fault | Default measured | Always A first | Always B first |
|---|---:|---:|---:|
| 1 | 140 | 64 | 216 |
| 2 | 140 | 216 | 64 |
| 0 | 320 | 320 | 320 |

A blocked branch takes three nodes beyond the root and an open branch takes distance plus one. Both open branches must be checked. The original `work` precharges by group width. In row order charges are 262, 262, 472 for time and 390, 396, 708 for width.

Look for opposite preferences after A and B training, gains on matched cases and losses on mismatches. Over an equal mix either extreme order totals 600 nodes. Both-open cases expose overhead. An unchanged priority or a fixed rule equally good in both groups cannot demonstrate learning. With extra pruning compare against the same kernel with empty memory and treat these counts as reference values.
