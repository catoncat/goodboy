# Which parts of history can be forgotten?

[goodboy-future](../../tools/goodboy-future) is an executable research frontend. Given legal operations, observations and business rules, it derives state and generates a standalone Goodboy program. It finds a shortest continuation distinguishing two histories, called a Spark here, or proves equivalence for all future operations in this language.

The [source](../../tools/intent42/future.py) and research archive (local archive, `../../dist/goodboy-0.4.2-research.tar.gz`) are separate from the Goodboy 0.4.2 public compiler and competition entry.

## Can old state support a new rule?

Two regions, red and blue, and two versions, old and new, use 0 for red or old and 1 for blue or new. Under the [original rates](../../tests/billing.future) each new registration incurs one charge for each earlier registration. All memberships are tier one.

```text
stream members(region: 0..1, revision: 0..1)
allow append
observe total
let upgrade = 30 if a.revision < b.revision else 0
let legacy = 9 if a.revision > b.revision else 0
let border = 72 if a.region != b.region else 0
total = sum 49 + upgrade + legacy + border for a,b in members where a before b
```

A registers red-old then blue-new. B registers blue-old then red-new. See the [CLI and compiled replay](future-cli.log).

| Operations and charges | Current A / B | Shortest witness | Later A / B |
|---|---:|---|---:|
| Original, append only | 151 / 151 | No distinguishing continuation | Both 351 after appending red-new |
| [Add 10 cents for an upgrade in the same region](../../tests/billing-changed.future) | 151 / 151 | Append red-new | 361 / 351 |
| [Original, undo allowed](../../tests/billing-undo.future) | 151 / 151 | Undo once, append red-old | 49 / 121 |

The new rate needs **the association between region and version**. Old state knows how many registrations are red and how many are old but cannot recover how many are both. Enumerating from the empty history, the tool found the collision by the 12th history. The [migration report](migration.json) shows both histories and the witness. A universally correct migration needs event replay or other records that recover the association.

`observe total, length` also exposes length. Empty and singleton histories both cost 0, yet differ immediately in length. Undo on an empty history does nothing. Both operation legality and the observation contract are semantic.

## Why checking one append can prove equivalence

Let M[a,b] denote the contribution of earlier event a and later event b. T is the visible total. For each legal event x, Z[x] is the extra cost of appending x now.

```text
Z[x] = Σ M[a,x] over every occurrence a in the history
Appending x changes T to T + Z[x]
Each Z[y] becomes Z[y] + M[x,y]
```

Arithmetic wraps modulo 2³². T retains the observable effect of order. Field bounds enumerate all possible x and the rules are pure. Unequal totals differ on the empty continuation. If T agrees but Z[x] differs, append x. If T and all Z agree, appending the same event preserves equality component by component. Induction covers every finite continuation. Compare length too when visible.

With undo, one vector is insufficient. Step backward through both histories together, comparing observations and every single append at each depth. A shortest witness needs only undos followed by at most one append. Adjacent append and undo cancel unless a shorter prefix already distinguishes the histories. Cancellation leaves undos followed by appends, for which the previous criterion applies. Stop once both histories are empty. The interpreter recomputes prefixes and can take quadratic time. Generated programs update accumulators directly on undo. The proof depends on stack undo and this observation contract. Arbitrary edits, transactions, time and external effects need separate reasoning.

## Deriving state from witnesses

1. Keep current observations only. Enumerate histories up to length two. If two histories agree on retained questions but differ after an append, add that question. Repeat until no short counterexample remains, recording each witness.
2. Try question orders based on witnesses, natural order, reverse order, column sums and perturbations. The offline tool uses these researcher-designed moves to generate state and updates. Rank candidates by state count, then nonzero reads and coefficient magnitudes.
3. Each column is a possible future question. Solve column relations with exact fractions. Eliminate a column only when integer coefficients reconstruct it. Verify every legal event pair against the product of the readout and update matrices. Integer identities reduce modulo 2³² after arbitrary accumulation, so runtime needs no division.
4. Each retained question is observable by one legal append. With append only, two compressed states agree exactly when all future observations agree. This does not establish minimum bits or fastest code. With undo, a stack of representative event codes restores the preceding vector before reversing the charge. Its sufficiency is established, its minimality remains open.

The original questions are red-old, blue-old, red-new and blue-new. The [program](future-billing.boy) stores the first three and reconstructs `Z[3] = Z[1] + Z[2] - Z[0]`. Both histories yield [179, 179, 200, 200]. The upgrade surcharge gives [179, 179, 210, 200] and [179, 179, 200, 210]. The generator then keeps all four.

For two histories, `spark` uses the exact criterion above. For two rule sets, `migrate` performs bounded collision search in order of increasing history length, by default depth three and up to 30,000 histories. One collision disproves sufficiency. If no witness appears it returns `unknown`, even when comparing a rule with itself.

## Independent application and cost

After freezing the [language, generator and tests](future-freeze.json), the tool read independently prepared [short-film distribution rules](../../tests/independent.future). Each registered director receives all earlier films. Rates depend on original, subtitle or audio-description versions and language matches. Four languages, three durations and three versions yield 36 records. Three short witnesses guided ordering, followed by verification of the entire matrix. The generator retained questions 0, 12, 13 and 14, reconstructing the rest. The [resulting source](future-program.boy) runs on ordinary Goodboy offline.

[Baseline](future-freeze.log) and [new application](future-test.log) used the same Mac ARM64 release driver. The baseline stores one count per record and compiles the same rate function. Each process read five batches totaling 253,275 operations including intermediate queries and final output. After warm-up, ten interleaved pairs measured median process CPU and the median of within-round speed ratios separately.

| Contract | Counts → questions | Search CPU ms | Build CPU ms, baseline / new | Run CPU μs, baseline / new | Speedup | Wins |
|---|---:|---:|---:|---:|---:|---:|
| Original | 4 → 3 | 0.52 | 121.9 / 93.3 | 5,149 / 5,294 | 0.971× | 3/10 |
| New rate | 4 → 4 | 0.59 | 104.1 / 102.9 | 6,071 / 5,972 | 0.987× | 5/10 |
| Original with undo | 4 → 3 | 0.55 | 114.9 / 115.4 | 5,639 / 5,674 | 0.995× | 4/10 |
| Original with length | 4 → 3 | 0.56 | 104.8 / 107.5 | 6,918 / 6,808 | 1.006× | 5/10 |
| Film distribution | 36 → 4 | 24.41 | 134.1 / 109.8 | 5,230 / 5,182 | 1.023× | 7/10 |
| Films with undo | 36 → 4 | 20.51 | 121.6 / 111.4 | 6,092 / 5,933 | 1.008× | 5/10 |

State counts include only history-dependent 32-bit charge auxiliaries. Both methods also store the total and optionally length and undo stack. Film auxiliaries shrank from 144 bytes to 16. Readout and update tables, object overhead, input lines and undo stacks cost extra. Both film variants had 2,112 KiB RSS without undo and 2,688 KiB with it. Programs read complete input lines. A persistent per-event service remains untested. Less logical state gave no reliable end-to-end or process memory gain. Updating vectors costs time, making simple counts an important baseline.

[Independent verification](../../tools/intent42/future_study.py) compared 210 short history pairs per small contract and enumerated continuations to verify shortest lengths. The four contracts passed 1,370, 1,370, 3,911 and 1,370 execution checks. Film variants passed 1,338 and 1,412. Cases include duplicates, empty undo, intermediate observations and over 100,000 accumulations. Enumeration checks the implementation. The proof for all futures rests on transition and matrix identities.

## Reproduction

```sh
make -s kit
tools/goodboy-future build tests/billing.future build/billing-demo
printf '%s\n' '[{"region":0,"revision":0},{"region":1,"revision":1},"?",{"region":0,"revision":1}]' | tools/goodboy-future run build/billing-demo
tools/goodboy-future migrate tests/billing.future tests/billing-changed.future
printf '%s\n' '[{"region":0,"revision":0},{"region":1,"revision":1}]' '[{"region":1,"revision":0},{"region":0,"revision":1}]' | tools/goodboy-future spark tests/billing-undo.future
shasum -a 256 -c evidence/v42/future.sha256
python3 -B tools/intent42/future_study.py report evidence/v42/future-freeze.json
python3 -B tools/intent42/future_study.py report evidence/v42/future-test.json
```

Each JSON line is an independent history. `"?"` observes, `"undo"` reverses and each line ends with an implicit observation. `spark` accepts two registration-only histories, then permits every contracted operation. Use a new build directory. Add `--hist` for equivalent per-type counting. For new timings run at the research root with fresh output paths.

```sh
lab=$(mktemp -d)
python3 -B tools/intent42/future_study.py freeze "$lab/train.json"
python3 -B tools/intent42/future_study.py test "$lab/test.json" evidence/v42/future-freeze.json
```
