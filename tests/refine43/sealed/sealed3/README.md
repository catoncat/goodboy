# Proofing glass negatives

The emulsion orientation and exposure position are hidden. File a neutral, front-facing proof by the deadline through slow automatic controls or readings and manual adjustments.

## Inputs

Rows give format, tick budget and panel. `clear` and `hood` start at positions 0–4, `strip` at 1–3. Each may face either way. Manual range is always 0–4. Exact deadline completion is allowed.

| Control | Effect or reply | Ticks |
|---|---|---|
| meter strip | `mark x` for front or `mark (4−x)` for back using decimal digits | Front 1, back 2 |
| read notch | `front up` or `back up`. Legal everywhere for clear, at 1–3 for hood, at 2 for strip | 1 |
| one brighter | Increase by one within range | 1 |
| one darker | Decrease by one within range | 1 |
| turn holder | Reverse face without changing position | 1 |
| auto level | Move one step toward 2, staying at 2 | 3 |
| auto face | Set front up | Front 2, back 4 except hood back 5 |
| file proof | Terminate, legal only front up at 2 | 1 |

Only the first two controls answer. Duration is private and cannot guide branching. Each action must be legal and affordable in every remaining history, charging actual duration separately. Guarantee filing, minimize worst queries and prefer the earliest panel entry at every decision. A deterministic reply still costs one query.

`bench` uses table order. `rack` uses one darker, turn holder, one brighter, auto face, auto level, read notch, meter strip, file proof. Physical rules stay fixed.

## Independent checks

Run from the root. The optional memory path goes to both controller and plan via `--memory`. The experimental driver accepts version 94 memory and delegates to the ordinary toolchain without it.

```sh
nice -n 16 python3 -B tests/refine43/sealed/sealed3/judge.py tools/refine43/goodboy evidence/refine43/probe/paired.mem
nice -n 16 python3 -B tests/refine43/sealed/sealed3/judge.py tools/refine43/goodboy
```

The oracle uses signed midpoint offsets and face signs, retaining all histories even after physical states merge. Enumerate legal actions in panel order, group by visible reply and recursively minimize worst-case query counts. Check complete output and status per start plus EOF and unknown replies at all reachable query prefixes. Infeasibility requires exit 3 and no actions. Capacity exhaustion proves nothing.

Compile the controller once. Invoke `plan` separately for each input. Verify declared worst-case queries and deadline, compile independently, remove generated source and repeat replay and error checks. An infeasible plan must exit 3 without source. Temporary outputs are cleaned automatically. Inputs were fixed before execution. Both panels test ties within the same mechanism.
