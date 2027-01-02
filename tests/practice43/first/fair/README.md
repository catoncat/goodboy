# Calibrating two projection drums

Both three-position drums must return to 0. Each starts at 0, 1 or 2 and film tint has three values. All 27 starts are possible. Only requested readings are visible.

| Button | Ticks | Effect |
|---|---:|---|
| 0 | 1 | Flash returns 3 × tint + fringe, then permanently disables all readings |
| 1, 2 | 1 | Read x or y without moving |
| 3, 4 | 1 | Advance x or y modulo 3 |
| 5, 6 | 4 | Reset x or y to zero |
| 7 | 1 | Couple aligned drums to reset both, otherwise jam permanently |

The optical head is known. Fringe is `gap` (x−y) or `sum` (x+y) modulo 3. Tint is mechanically irrelevant. Initially both heads give nine equally sized branches with three cases each and identical cost and future access.

With gap 0 couple directly. For gap 1 advance y first, for 2 advance x. Each initial sum branch retains all gaps. Advancing shifts them and resetting one drum leaves the other uncertain. Guaranteeing alignment now needs both resets. Branch shape alone misses this difference. Reading an axis before flashing makes sum informative too.

## Worst-case readings

| Head | 2 ticks | 3 | 4 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|
| sum | Infeasible | Infeasible | 2 | 2 | 1 | 0 |
| gap | Infeasible | 1 | 1 | 1 | 1 | 0 |

Without questions reset both. With seven ticks reset one, read the other, advance at most once and couple. With four ticks read both and finish within two moves. Original, reversed and interleaved orders map increasing IDs to physical buttons. Ties favor lowest ID. The 36 cases pair twelve physical conditions.

## Reproduce

The headerless `cases.tsv` gives head, deadline and permutation. From the built repository root set `D` to this directory.

```sh
d=$(mktemp -d)
build/goodboy plan "$d/product.boy" "$D/model.boy" -- gap 3 01234567
cat "$d/product.boy"
unlink "$d/product.boy"
rmdir "$d"
python3 -B "$D/judge.py"
```

The standard-library `judge.py` projects 27 starts to nine positions and checks increasing observation limits using a transition table. Only the flash reveals tint, after which reading stops. Restore true tint for each reply and check IDs against local branch optima. Default `--action-shape` and `release` compile the rules once. Obtain plans separately, rename entry points and compile together. Only plan selection reaches the command line and only visible replies reach stdin. Set `--goodboy` for a toolchain or `--synth` for a compiled solver taking the three public arguments and emitting a plan or exit 3 with empty stdout.

The baseline reported 9 infeasible and passed 729 native replays of 27 products. No timing or search effort was measured. Goodboy did not receive projected states.
