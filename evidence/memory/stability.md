# Invoice sensitivity and direct grouping for printing

With the original fixed seed, guided search found 14 terms on only two of ten one-rate perturbations. Two variants yielded no decomposition within 16 terms. An independent 14-term construction works for all ten and the original. Direct grouping also recovers all 12 product terms of the archived printing solution.

This [development audit](protocol.md) reuses [invoice data](../v42/mystery.json), [intent development records](../v42/intent-freeze.json) and the [printing archive](../v42/intent-blind.json). It does not retime applications. [Script](../../tools/remember/stability.py) · [Case data](stability.json) · [Replay](stability.log)

## Seeds and search budgets

The [original engine](../../tools/raw42/discover.py) and [intent compiler](../../tools/intent42/compiler.py) both call `discover.synthesize` with different seeds.

- **engine** uses the first 64 bits of the original discover.py SHA-256, 1315408179435146420, independent of rates.
- **response** hashes 4,096 decimal charges, a then b, one newline after each. The first 64 bits give 9397369838318194588 for the original table. A single change also changes the random stream.
- **held** reuses that original response seed across variants to isolate the effect of the stream.

Registration, mutual testing, upgrade, legacy read and cross-border rates were (40, 9, 30, 9, 36). The two nines vary independently. The [independent charge function](../../tools/raw42/mystery.py) and [specification](../../tests/invoice.intent) agree on the original matrix.

Proposal indices start at one. Paths have at most 16 terms. Random search tries one direction per step and guided search compares up to five. At 144 proposals each they accepted 144 and 29 directions respectively, including restarts. Equal proposals do not equalize paths or CPU.

| Original | Proposals at first completion | Distinct decompositions | Selected terms | Static cost |
| --- | ---: | ---: | ---: | ---: |
| engine random | 64 | 3 | 16 | 176 |
| engine guided | 70 | 2 | 14 | 154 |
| response random | 16 | 4 | 15 | 165 |
| response guided | 75 | 1 | 15 | 165 |

In the random engine trace, proposals 64, 80 and 128 cleared the residual. Guided proposal 66 reached zero but selection waited for candidates 66–70, so `first` records 70. A second solution appeared at 136. Both 144-step traces and the archived intent-guided trace matched in direction digests, acceptances, residuals, first solutions, counts and decompositions. CPU readings were excluded.

## Single-rate changes

Each pair is the selected random / guided term count under static scoring. A dash means no exact decomposition within 144 proposals and 16 terms. Every retained candidate reconstructs all 4,096 entries under unsigned 32-bit semantics.

| Change | engine | response | held | Direct |
| --- | ---: | ---: | ---: | ---: |
| Registration 40 → 39 | 15 / 16 | 15 / 15 | 15 / 14 | 14 |
| Registration 40 → 41 | 14 / — | 16 / 15 | 15 / — | 14 |
| Mutual 9 → 8 | 15 / 14 | 15 / 16 | 15 / 15 | 14 |
| Mutual 9 → 10 | 14 / 15 | 15 / — | 14 / 16 | 14 |
| Upgrade 30 → 29 | 15 / 15 | 16 / 14 | 14 / 15 | 14 |
| Upgrade 30 → 31 | 15 / 14 | 16 / 15 | 15 / 14 | 14 |
| Legacy 9 → 8 | 15 / 16 | 15 / 15 | 15 / 16 | 14 |
| Legacy 9 → 10 | 15 / 16 | 16 / 15 | 15 / 15 | 14 |
| Cross-border 36 → 35 | 15 / — | 14 / 14 | 15 / 14 | 14 |
| Cross-border 36 → 37 | — / 16 | 15 / 15 | 15 / 16 | 14 |
| Exact solutions | 9 / 8 | 10 / 9 | 10 / 9 | 10 |
| Selected 14 terms | 2 / 2 | 1 / 2 | 2 / 3 | 10 |

At registration 41, engine random found 14 terms but guided exhausted its budget. Between response and held, count or success changed six times for random and eight for guided. Two neighboring perturbations per rate cannot estimate success on arbitrary new tasks.

## Direct invoice construction

Let the earlier event a have revision, region and level r, c, s. For later b use R, C, t. Denote the five rates in order by F, P, U, L and B. Brackets are indicator functions.

```text
M[a,b] = F + P·s·t
       + U·s·max(R−r,0) + L·t·max(r−R,0)
       + B·(s+t)·[c≠C]
```

Sum products u(a)·v(b) for the following groups, using ordinary integers or 32-bit wraparound.

| Index | u(a) | v(b) | Terms |
| --- | --- | --- | ---: |
| Region i = 0…3 | [c=i] | F + B·t·[i≠C] | 4 |
| Region i = 0…3 | s·[c=i] | P·t + B·[i≠C] | 4 |
| Revision i = 0…2 | s·[r=i] | U·max(R−i,0) | 3 |
| Revision i = 1…3 | [r=i] | L·t·max(i−R,0) | 3 |

The construction uses the known charge structure. Generic search sees only the matrix. Integer checks cover 45,056 entries, 4,096 per table. Static cost is 151 throughout and does not measure runtime.

For row and column indices `0,1,2,3,4,8,12,16,17,18,19,20,24,28`, exact elimination gives determinant −252960462071857152000 on the original. The same order-14 minor remains nonzero on every variant. With the construction this proves rational rank 14. It implies no minimum for arbitrary modulo-2³² programs or runtime.

## Printing by row grouping

The [printing task](../../tools/intent42/sealed_case.py) has four presses, five durations and three levels, totaling 60 events. Charges multiply earlier duration by waiting rates and level differences on the same press, otherwise zero. At fixed press and earlier level, duration scales the row. Internal codes 60–63 alias the first four events. Verification covers 4,096 entries including 3,600 legal ordered pairs.

For each nonzero row compute GCD g and group identical integer vectors after dividing by g. Each update adds g to one state using only the matrix.

| Method | First exact | Distinct solutions | Selected terms | Maximum sparse accesses |
| --- | ---: | ---: | ---: | ---: |
| Row GCD | Direct | Direct | 12 | 1 |
| Random | 14 / 144 | 11 | 12 | 1 |
| Guided | 12 / 144 | 12 | 12 | 1 |

Both [sparse searches](../../tools/raw42/reinvent.py) used response seed 11229517927334624182. The guided trace matched the archive. Calibration selected `sparse` with identical source. Sorting paired vectors gives **identical coefficients** for grouping, random, guided and the archive, digest `ac694414963784d7fbac26a3c5f6980228ce6a67c1ec297e60c766bd26295221`. Every matrix was checked. Taking two-minute jobs for each press and level gives an order-12 minor of 167772160000 and rational rank 12.

[Ten earlier measurements](../v42/intent-blind.log) gave median whole-process CPU 8,383.5 µs for histograms and 6,717 µs for the selected solution. Paired speedup was 1.2302× with 10/10 wins. This supports sparse representation but isolates no advantage from guided search. Reordering equal coefficients can still change binary output.

## Reproduction

Use Python 3.11+ from the root. The commands read results, replay search and verify deterministic digests, then demonstrate `variants()`, which yields a label and matrix of tuple rows in table order.

```sh
python3 -B tools/remember/stability.py --read
nice -n 15 python3 -B tools/remember/stability.py
python3 -B - <<'PY'
from tools.remember.stability import variants
for name, matrix in variants():
    print(name, len(matrix), len(matrix[0]))
PY
```

The optional `--record` overwrites `stability.json`. Standard output corresponds to `stability.log`. Normal replay needs neither overwrite.
