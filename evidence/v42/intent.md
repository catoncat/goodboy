# Deriving an algorithm from business rules

**Research prototype separate from Goodboy 0.4.2 and the competition entry.** Source programs declare event types, order and observation timing. The frontend determines which work may be deferred and which must remain sequential. It emits ordinary Goodboy source and a standalone application offline.

The held-out [print shop](../../tests/heldout.intent) has four presses, each processing jobs in arrival order. Every minute of earlier work on a press earns waiting compensation for later customers of that press at a service-tier rate.

```text
stream orders(press: 1..4, minutes: 2..6, tier: 1..3)
let rate = 5 * b.tier * (b.tier + 1) // 2
let penalty = 4 * gap(a.tier, b.tier) if a.tier < b.tier else 0
let delay = a.minutes * (rate + penalty)
let credit = delay if a.press == b.press else 0
total = sum credit for a,b in orders where a before b
```

The author specifies no queue, bit layout, accumulator, table or loop. The compiler enumerates 4 × 5 × 3 = 60 records and verifies 3,600 ordered pairs. A factorization gives 12 accumulators. Each order reads them and updates just one. The [generated update](intent-generated.boy) below uses tables derived from the rules offline.

```goodboy
each i in 12u { paid = paid + state[i] * p0[x * 12u + i]; }
state[p1[x]] = state[p1[x]] + p2[x];
```

In the [held-out application](intent-blind.log) six order batches shared one process. Paired CPU speedup over counting by type reached **1.230× with 10/10 wins**. Small requests showed no clear advantage. Search and build took about 3.31 seconds versus 1.06 seconds for direct counting.

The [next experiment](future.md) made legal operations and observations explicit so the compiler could derive which histories may merge.

## From intent to results

Run from the research root. Build into a new directory. The result can run repeatedly.

```sh
make -s kit
tools/goodboy-intent build tests/heldout.intent build/press-demo
printf '%s\n' '[{"press":1,"minutes":2,"tier":1},{"press":1,"minutes":3,"tier":1}]' | tools/goodboy-intent run build/press-demo
```

These orders give 10. Reversing them gives 15. Different presses give 0. Identical consecutive orders still count twice. Sorting fields or removing duplicates changes the outcome.

- The [CLI](../../tools/goodboy-intent) reads one JSON array per line. Objects must have exactly the declared fields with in-range integer values. It writes `source.intent`, `program.boy`, native `program` and `proof.json`. The latter records checks and candidates with no general formal proof claim.
- The [frontend](../../tools/intent42/front.py) parses pure expressions with Python's expression parser and builds its own representation node by node without executing user Python. Supported forms are nonnegative integers, fields, locals, addition, subtraction, multiplication, integer division, remainder, binary min, max and gap, a single comparison and conditionals. Gap is absolute difference. Unselected branches remain unevaluated.
- Fields use closed intervals in mixed radix, in declaration order with the first varying fastest. The search engine has 64 codes. During synthesis excess codes map to legal records. The finished application rejects them. Every valid combination must have u32 intermediates, nonzero divisors and contributions at most 65,535. Totals wrap modulo 2³².
- The [compiler](../../tools/intent42/compiler.py) supports sums over individual events or explicitly ordered pairs of occurrences. Repeated values remain distinct. The before relation may reverse variable declaration order.
- Total exposes only the final sum. Running exposes each prefix immediately, ruling out deferred settlement. Eligible implementations include per-type counts, online factorizations and single-event maps. In [payment by item](../../tests/cash.intent), three items minus 2 then one minus 1, priced at 12 per item, give [34, 45].

The binary reads one stream per line using bytes 48 plus record code. Total writes one decimal result per line. Running writes each prefix on its own line, then a single dot. The convenience JSON driver starts a process per request. Timing compares identical binary protocols including startup, reading, calculation and output, excluding Python JSON conversion and repeated launch overhead.

## Three authoring models

The first requires explicit traversal, order and encoding. The second retains an ordinary Goodboy function while an external caller specifies pair traversal, encoding and domain. The third declares these facts and required observations in the language. All share one backend and candidate set.

The first invoice implementation uses encoded events, one registration per array position.

```goodboy
each j in len(line) {
    let x = line[j] - 48u;
    each i in j { paid = paid + charge(line[i] - 48u, x); }
}
```

The second reuses the [original function](invoice-original.boy) with explicit format, region and tier extraction. For example, `(a >> 2u) & 3u` selects region. Its 549 characters compare with 424 for the [third form](../../tests/invoice.intent) including record types, rules and aggregation. Radio goes from 570 characters in the [old function](radio-original.boy) to 394 in the [new source](../../tests/radio.intent). These counts omit external conventions and do not measure learning time.

```text
stream invoice(revision: 0..3, country: 0..3, tier: 1..4)
let testing = 40 + 9 * a.tier * b.tier
let steps = gap(a.revision, b.revision)
let upgrade = 30 * a.tier * steps if a.revision < b.revision else 0
let legacy = 9 * b.tier * steps if a.revision > b.revision else 0
let border = 36 * (a.tier + b.tier) if a.country != b.country else 0
total = sum testing + upgrade + legacy + border for a,b in invoice where a before b
```

**Counterexample.** Reversing records 0 and 1 changes invoice fees from 79 to 58 and radio scores from 119 to 544. An unordered collection cannot describe these requirements. Changing invoices from total to running invalidates deferred settlement because every intermediate balance must be visible. Observable order constrains the program while hidden work can still move.

## Measurements

[Development](intent-freeze.json) used invoices and radio. The [mechanism and independent program digests](intent.sha256) preceded the first held-out run. The [print shop and Python judge](../../tools/intent42/sealed_case.py) loaded afterward without retuning. The [record](intent-blind.json) contains sources, generated code, candidates, selection, builds and process measurements.

| Task | Implementation | Build wall s | Program bytes | Process CPU μs | Wall μs | Peak RSS KiB | CPU vs counting |
|---|---|---:|---:|---:|---:|---:|---:|
| Invoice | Counts | 0.965 | 74,480 | 7,760 | 8,770 | 2,160 | 1.000× |
| Invoice | Old function + search | 3.127 | 91,008 | 6,936 | 8,045 | 2,176 | 1.122× |
| Invoice | New semantics + search | 2.882 | 91,008 | 6,897 | 8,008 | 2,176 | 1.118× |
| Radio | Counts | 1.070 | 74,480 | 7,880 | 9,106 | 2,160 | 1.000× |
| Radio | Old function + search | 2.839 | 91,024 | 7,120 | 8,338 | 2,192 | 1.101× |
| Radio | New semantics + search | 2.927 | 91,024 | 7,055 | 8,279 | 2,192 | 1.113× |
| Print shop | Counts | 1.063 | 74,496 | 8,384 | 9,856 | 2,160 | 1.000× |
| Print shop | New semantics + search | 3.309 | 74,496 | 6,717 | 8,031 | 2,176 | 1.230× |

Build times include parsing, exhaustive checks, toolchain calls, candidate tests and selection. The old function also underwent new semantic checks for equivalence. These times exceed the scope of ordinary goodboy release. Both forms selected deferred settlement for invoices and radio, with different binary digests. Direct new/old speedups of 1.0075× and 1.0054× showed no practical difference. Algorithm choice transferred to the old form. Language benefits were checked declarations and removal of manual encoding.

- The two development programs exhausted 4,096 pairs each and print shop 3,600. Each candidate also checked empty input, every singleton and four longer streams against independent Python rules. Running compared all prefixes. The frontend rejected 12 static errors and 6 invalid records while skipping unselected division by zero.
- Build selection used three locally generated legal batches and 6 rounds per candidate. A separate 6 batches of lengths 9,113 to 97,153 ran for 10 rounds with random order and its reverse. Speedups are median within-round CPU ratios. Times are individual medians. Mac ARM64, one local process at a time.
- Direct pair interpretation ran only on 9 short requests up to 848 items. Median CPU was 1,436 μs for invoices, 1,360 for radio and 1,312 for print shop. Quadratic loops were avoided near 100,000 items. Ratios across short and long runs are invalid.
- The frontend accepts one finite stream with one unary or binary aggregation and at most 64 record types. The discovery mechanism has a limited representation. It remains separate from the general frontend, supports neither arbitrary effects nor infinite domains, and uses no exported model weights or internal state.

## Reproduction

```sh
make -s kit
shasum -a 256 -c evidence/v42/intent.sha256
python3 -B tools/intent42/study.py report evidence/v42/intent-freeze.json
python3 -B tools/intent42/study.py report evidence/v42/intent-blind.json
lab=$(mktemp -d)
python3 -B tools/intent42/study.py freeze "$lab/train.json"
python3 -B tools/intent42/study.py test "$lab/test.json" evidence/v42/intent-freeze.json
```

The last step recovers the original inputs from archived digests. New builds and timings can select different winners. See [syntax and interpreter](../../tools/intent42/front.py), [generation and checks](../../tools/intent42/compiler.py), [comparison](../../tools/intent42/study.py) and [offline search](offline.md).
