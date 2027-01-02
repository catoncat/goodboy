# First freeze: inferring state from black-box readings

The known cumulative mean passed two fresh history sets. The independent held-out application and the development sliding window both failed. This study measures state discovery from repeatable branches of a scalar observation.

## Finding a coordinate

Appending 84 to the same reading 83/1 produced either 499/6 or 416/5. No deterministic update from that reading and input alone can return both values. Training therefore took four branches at each of 32 starts and tested six actions on 160 snapshots, totaling 32 creations and 1,088 appends. Fitting used 128 parent-child transitions without the true counts.

Stack the current reading and six probe results in seven columns. Three differences per four siblings give 96 rows. On the default mean, rank was two and five nonconstant directions were found. The selected direction was `t = R(84) − R(83)`, where R(a) appends a to a snapshot. The learner fitted `t′ = t/(1+t)`, mapped the double fixed point zero to infinity via `z = 1/t`, then refitted the updates for current reading y and input x.

```text
y′ = (y*z − y + x) / z
z′ = z + 1
```

For a cumulative mean with n samples, `R(a) = (n*y+a)/(n+1)`. A probe gap g gives difference g/(n+1), so the default coordinate equals n+1. Increasing the gap to seven changed probes to 83, 90, 68, 114, 20, 210. The learned updates were `y′ = (7*y*z − y + x)/(7*z)` and `z′ = (7*z+1)/7`. All 2,080 post hoc checks gave 7z = n+1 and 1,788 coordinates were nonintegral.

## Equal-budget controls

| Group | Exact fits / attempts | Plan | Formula cost | Calibration appends per start | Coordinate checked afterward |
| --- | ---: | --- | ---: | ---: | --- |
| stock | 15/17 | 5.0 | 14 | 2 | n+1 |
| repeat, new training and test seeds | 15/17 | 5.0 | 14 | 2 | n+1 |
| gap, spacing 7 | 15/17 | 5.0 | 23 | 2 | (n+1)/7 |
| ablate-reading, current only | 0/1 | Rejected | — | — | — |
| ablate-raw, single branch | 5/7 | 1.1 | 68 | 1 | (n*y+84)/(n+1) |
| ablate-linear, no coordinate change | 5/6 | 4.0 | 15 | 2 | 1/(n+1) |
| ablate-space, no single branch | 10/11 | 5.0 | 14 | 2 | n+1 |
| ablate-curve, Newton differences and transform | 2/7 | 3.1 | 14 | 2 | n+1 |
| sliding, known window | 0/13 | Rejected | — | — | — |
| unseen, held out | 0/9 | Rejected | — | — | — |

Exact fits come from `trace`. Each nonzero coefficient c costs 1 + floor(log₂|c|), with two extra for quadratic terms and six for nonconstant denominator terms. A constant denominator of one is free. First occurrence wins ties. The score excludes calibration, runtime and singularities. The transform reduced cost from 15 to 14. Newton differences also achieved 14 without a test accuracy difference.

## Validation and costs

Each successful variant calibrated 32 fresh starts. After calibration, the judge obtained 64 future readings per start and shut down the oracle before prediction. Each variant matched 32/32 initial readings, 2,048/2,048 future readings and 2,080/2,080 hidden coordinates. Initial readings are calibrated separately. Stock, gap and four successful ablations shared identical futures. Only repeat used a new batch. Combined coverage is 64 starts and 4,096 future steps.

| Batch | Initial n | Full n range | Inputs | Noninteger readings including starts |
| --- | ---: | ---: | ---: | ---: |
| stock | 281–9702 | 281–9766 | −1000 to 1000 | 2068/2080 |
| repeat | 229–9888 | 229–9952 | −1000 to 1000 | 2067/2080 |

Stock discovery took 6,782 µs CPU, 23,780 µs wall time and 1,753,088 bytes peak RSS. Calibration used 32 creations and 64 appends in 1,510 µs CPU. The judge made another 2,048 appends. Prediction across 32 processes took 52,644 µs CPU with maximum single-process RSS of 1,654,784 bytes. Overlapping wall times include startup and waits. The [summary](summary.txt) records requests, costs and exit codes. Missing stages are unmeasured.

- **Single-branch singularity.** For z ≠ y, n = (84−z)/(z−y). At a mean of 84 the probe also returns 84. Denominators `84−y` and `84−2*y+z` both vanish. Running the generated program with arguments `84 1 84 1` and input `0` gives `goodboy: zero denominator` and exit 2. Histories [84] and [84,84] agree under this probe but yield 42 and 56 after zero.
- **Sliding window.** At y=−1367/11 and x=161 the successor is −1938/11 or −1676/11. Twelve other candidates lack exact coordinate updates.
- **Unseen application.** At y=123 and x=124 the successor is 124 or 247. Eight further candidates lack exact reading updates. Both failures exited 2 during training and constrain only the tested representation and fitter.

## Replay

From the root, use shell, awk and cmp.

```sh
sh tests/native43/summarize.sh evidence/native43/observations | cmp - evidence/native43/summary.txt
```

The check follows the [protocol](protocol.md) and [frozen learner](frozen/compiler/observer.h). It verifies budgets, formulas, scores, resources, reduced fractions, sums, lengths and coordinate updates from every start. Integer intermediates stay below 2⁵³ for the recorded expressions. It rechecks sanitized tables without retraining and cannot establish chronology or an unknown rule from logs alone. Generated rational arithmetic remains subject to signed integer limits.
