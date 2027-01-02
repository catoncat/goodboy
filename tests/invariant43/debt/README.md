# Separating representation cost from reselection

For each opened primary and further case run three independent searches without retraining the five gates.

- A selects on the original normally.
- B runs the unchanged `other` rewrite with A's policy ID. Read the table, compute features, sort and search afresh without sharing ordering, history or answers.
- C runs the same rewrite with native reselection.

B−A measures representation change under a fixed policy. C−B isolates reselection. Their sum is C−A but the decomposition depends on order. B requires access to the original choice and serves only as a diagnostic.

## Limit of 50,000 transition reads

| Group | Gate | Switched | Correct A→B→C | Rescued / lost | Reads B−A | Reads C−B |
|---|---|---:|---|---|---:|---:|
| Primary 76 | g0 | 10 | 65→65→64 | 0 / 1 | +220859 | −35901 |
| Primary | g1 | 20 | 64→63→65 | 3 / 1 | +161095 | −78645 |
| Primary | g2 | 22 | 67→65→64 | 0 / 1 | +106919 | +1659 |
| Primary | g3 | 7 | 66→65→65 | 0 / 0 | +100077 | −3519 |
| Primary | g4 | 24 | 63→62→59 | 0 / 3 | +157860 | +132996 |
| Further 48 | g0 | 6 | 32→29→29 | 0 / 0 | +30670 | +1569 |
| Further | g1 | 8 | 32→29→29 | 0 / 0 | +32373 | −1387 |
| Further | g2 | 9 | 33→31→31 | 0 / 0 | −24316 | +41685 |
| Further | g3 | 4 | 31→29→29 | 0 / 0 | +63824 | −92 |
| Further | g4 | 7 | 33→27→26 | 0 / 1 | +51619 | −32090 |

Gate 4 lost one primary case from rewriting and three more from reselection, two cube cases and one routing case. Pixel intensity and calibration tied. In the further group, all 24 film-registration cases kept their branch but fell from 11 successes to 5. Dual-axis cameras went 22→22→21 with seven switches. Budget truncation complicates read comparisons.

Held2 case 22 has an all-length certificate and answer `cacbee`. At a two-million limit, g1 switches 122→9, reducing reads from 64,777 to 27,430. Gate 4 switches 449→411, raising reads from 38,908 to 75,241. At 50,000 the first saves a case and the second loses it.

At two million all modes and gates solved both groups. Gate 4 primary totals were 1,668,505→2,093,422→2,316,925 and further totals 3,010,307→3,917,694→3,894,124. Film registration accounted for 902,896 of 907,387 extra fixed-policy reads despite stable gate features.

## Reproduce

Run `python3 -B replay.py ROOT MODEL OUT` here with repository, frozen native binary and output directory. The 124 pairs, five gates and two limits give 1,240 triples. All 2,480 A/C choices, answers, reads, expansions, rounds and traces matched the archive. One run took about 0.74 seconds and 28 MB peak memory. Reuse independently verified answers and directly execute positives. Original all-length proofs covered 76 primary and 24 further pairs. The other 24 remain unknown in this comparison.

[Records](out/records.csv) and [summaries](out/summary.csv) separate limits, six applications and two groups. `original`, `fixed` and `native` mean A, B, C. `edit` and `switch` mean B−A and C−B. Expansions count candidates. A `?` denotes overrun and earns no credit. `both_ok` selects only cases where B and C succeed and may bias estimates.

Use multiple `--group DIR` options for distinct named directories containing aligned `cases.txt` and `pairs.txt` and optional `answers.txt`. The public checker verifies identical shortest lexicographic answers and stops on overrun. This `shortlex` proof does not establish all-length equivalence. FreshA and freshB reproduced all ten default summaries via this interface.
