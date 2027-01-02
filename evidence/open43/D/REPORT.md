# Choosing probes from counterexamples

The entry point `learn(ask, emit)` in `policy.py` starts fresh per device. This import-free Python policy precomputes only a fixed Boolean cube independent of readings. It has no external state, trained parameters or cross-device learning.

## Untuned seeds 701–706

Six devices in each of 32 classes cover random tables, logic, numerical rules, rare exceptions and noise. Exact counts include withheld tables. Unseen accuracy excludes measured cells. Scores are totals.

| Probes | Exact | Unseen | Accepted | Wrong accepted | Score |
|---:|---:|---:|---:|---:|---:|
|24|76/192 (39.6%)|75.5%|60|2|+50|
|48|152/192 (79.2%)|92.6%|115|0|+115|
|96|174/192 (90.6%)|95.9%|152|0|+152|

Low-priority single-threaded Python 3.14.7 import used 41.774 ms CPU. An entire device averaged 15.89 ms including callbacks. Peak RSS was 23,838,720 bytes. Sampling every third device from seed 909 gave 11 identical repeated query sequences and checkpoint records. Python 3.11 was not tested separately. Standard-library development scripts alone measure time.

## Inference

1. Unequal readings cannot share a cell. Try coordinate projections, flipped counts and XOR translation quotients. Conflicts eliminate partitions or whole families of translation directions. For minority colors, construct the smallest affine space from sample differences and veto it when it includes a contrary color.
2. Any two of the low bit, high bit and their XOR can recover the full table. Try low-degree Boolean polynomials, carry and bit branches. For joint readings try monochrome face peeling, ordered boundaries, periods, comparisons and cyclic steps. For complex tables split the switches into two groups and express observations as XOR equations between unknown tables. Contradictory cycles reject a split.
3. Rank by estimated cost including parameters, holes and branches. The initial 16 points cover every triple. Later batches have 4, 4, 12, 12, 24 and 24 probes. Test boundaries and neighbors of rare labels, fill low-cost partitions, query disagreements and finish with a fixed dispersed sequence. Refit whenever a new reading conflicts with the previous table. Notes compare only the last batch against its prior prediction.
4. Positive expected utility requires more than 80% exact-table probability. Empirical filters use minimum samples, close alternatives, recent errors and rare values. These are uncalibrated. Constant tables can hide singleton exceptions and are withheld.

Seed 702's cubic and 705's partial count were wrongly accepted at 24, missing 104 and 48 cells. At 96, none of six seven-variable random tables or six pure noise devices was exact. Development and validation share generators. Any unseen cell can change without changing prior probes, precluding a distribution-free guarantee.

## Replay

From the parent of the original output directory run `nice -n 15 python3 -B outputs/dev.py policy 701 6 verbose`. Each stdout row gives class, count, three groups of exact tables, unseen percentage, score and acceptance count, then average milliseconds. Stderr lists per-device errors with an exclamation mark for acceptance. See `validation.txt`, `validation.tsv` and [revision notes](development/notes.md). Replace `policy` with `initial` for the baseline.
