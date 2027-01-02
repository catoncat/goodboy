# Second freeze: consecutive probes

The [first freeze](observer-results.md) failed on the held-out energy task `unseen`. Consecutive probes and piecewise updates were designed afterward. All energy runs below are development results. Under the [second protocol](second.md), all three methods failed on the new application `extra`.

## Measurement

Instead of six independent probes, append 1000 six times to a copy and record Rᵢ at step i. When readings are in range integers and the final increments are equal and nonzero, extrapolate `z = R₆ − 6*(R₆−R₅)`. Keep the original reading y. Given 128 transitions, search for extrema of affine functions updating y and z from the old state. The [revision](observations/revise/program.boy) and [reseeded run](observations/energy-new/program.boy) produced identical code.

```text
y′ = max(z+x, y−z−x, y)
z′ = max(z+x, 0)
```

| Configuration | Training appends | Calibration per start | Future correct |
| --- | ---: | ---: | ---: |
| unseen, first attempt | 1088 | — | No program |
| revise, intercept and piecewise updates | 1088 | 6 | 2048/2048 |
| energy-rational, intercept with rational fit | 1088 | — | No program |
| energy-short, one probe with piecewise updates | 288 | 1 | 354/2048 |
| energy-new, new seeds and consecutive fallback | 2048 | 6 | 2048/2048 |
| extra-old, original | 1088 | — | No program |
| extra-new, consecutive fallback | 1088 | — | No program |
| extra-orbit, consecutive only | 128 | — | No program |

Each group creates 32 histories and takes 32 × 4 transitions. Six steps across 160 snapshots cost 960 appends, paid after the original budget in the reseeded group. Training and evaluation seeds were 814327 and 93249, then 22715 and 9318873. Each generated program matched 32/32 initial readings, excluded above. Replaying both updates matched all 6,144 archived transitions including wrong predictions. The hidden coordinate had no independent truth label.

## Why a single probe failed

The [short](observations/energy-short/blind.csv) and [six-step](observations/revise/blind.csv) runs shared actions, ground truth and history lengths. The short version missed 1,694 steps on 31 trajectories. One trajectory passed. The first mismatch in file order occurred at start 1, step 48. Input −602 yielded 4,760 instead of 4,867.

Two starts failed on step 1. At start 17, y was 1,683 and the six-step intercept 536. A single addition of 1,000 kept 536 + 1,000 below 1,683, hiding the change. At actual input −926 the six-step model correctly gave 1683−536+926 = 2073. The short model gave 1,926. A perfect training fit did not ensure sufficient calibration information.

## New application

With training seed 39427, `extra` gave successors 1025/2 and 1975/2 for the same y=1007/2 and x=1. Other candidates failed exact fitting. Both revised variants rejected snapshot 0 on the integer requirement before issuing consecutive probes, ending at 1,088 and 128 appends. All exited 2 before prediction with seed 3925471. Equal final increments alone do not guarantee continuation of a line.

Run from the project root to recompute initial and future matches and affected trajectory counts. Fraction comparisons use both numerator and denominator. The archive replaces opaque handles with start and row numbers.

```sh
for g in revise energy-short energy-new; do
  awk -F, -v g="$g" 'NR>1 {
    ok=($5==$7 && $6==$8)
    if (!$2) init+=ok
    else if (ok) hit++
    else if (!failed[$1]++) bad++
  } END {print g, init "/32", hit "/2048", bad+0}' "evidence/native43/observations/$g/blind.csv"
done
```
