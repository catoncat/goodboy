# From counterexamples to synthesized sorting passes

**Research only, outside Goodboy 0.4.2.** These three macOS ARM64 experiments did not run CompilerBench. They cannot predict leaderboard scores or Peak. Unlike [periodic ranking](magellan.md), this sorter receives a complete array of unsigned keys. It must return the full ascending permutation with equal-key indices in original or reverse order as requested.

The strongest result came from deadline accounting. Replacing fixed 11-bit radix windows with input-specific windows, while holding histogram and index handling constant, achieved **1.428× paired whole-process CPU speedup with 12/12 wins**. The full variant reached **1.462×** against release. On another held-out array set, fixed windows with the same index handling were slightly faster. One application cannot justify replacing the general sorter.

## 1. Letting a program choose observations

The [initial experiment](../../tools/raw42/lab.py) contained two arrays of 58,471 keys from the same data with width 254,019 and identical tie direction. See zero-based cases 21 and 22 in task 0 of the [raw record](raw-first.json).

| Order | Counting, μs | 11-bit radix, μs |
|---|---:|---:|
| Fully shuffled | 179 | **110** |
| Sorted with a few swaps | **137** | 222 |

Neither is monotone. [Release AUTO](../../runtime/order.c) selects counting for both from length and span. The first experiment fixed the sorting actions and let a candidate select left or right after reading a few keys.

| Task | Left | Right | Training arrays | New arrays after freeze |
|---|---|---|---:|---:|
| 0 | Counting | 11-bit radix | 42 | 18 |
| 1 | 8-bit radix | 11-bit radix | 48 | 18 |
| 2, transfer | 8-bit radix | Counting | 42 | 12 |

The [probe](../../tools/raw42/probe.c) reuses the runtime. Candidates influence cost but cannot write the permutation. Monotone inputs keep the shortcut and counting keeps its range checks. AUTO and both actions had one warm-up and five measured rounds. For each array, choosing right costs the log of median right time divided by median left time. Sort observations to choose a cut and direction, requiring identical decisions on ties. Training estimates omit observation cost.

- [named](../../tools/raw42/observe.h) selects one of 12 predefined quantities including length, span, descents, equalities, jump distances and varying-bit count. Span and varying bits are available from the existing scan.
- [raw](../../tools/raw42/observe.h) generates a start, stride, pair offset, one to five register instructions and a reduction. Operations include comparison, shifts, complement, bit counts and unsigned arithmetic. Each program reads 12 to 96 pairs and returns one number.

Round one proposed 192 random programs per family. On task 0, counting won 34 of 42 groups. Estimated speedups over counting were 1.0323× for named and 1.0296× for raw. On task 1, fixed 8-bit radix won 28 of 48 groups. Estimates were 1.0671× and 1.0798× respectively.

### Decoding the winner and shifting every key

Task 0's raw winner computes `max(key[p], n)` but discards it in favor of complementing `key[q]`. Taking the maximum of 48 samples and applying the cut and flip is equivalent to **selecting 11-bit radix only if the minimum sampled key is at least `0xc00013b9`**. Training used just three starting offsets, which this threshold happened to separate.

The [translation counterexample](../../tools/raw42/shift.py) starts from `10000 + 6 * ((i * 97) % 24576)` and adds `0xc0000000` to every key. Relative order, span 147,451 and varying mask `0x3fffe` remain unchanged. Each case ran 17 rounds with the frozen selector. See [measurements](raw-shift.json) and [summary](raw-shift.log).

| Offset | Counting, μs | 11-bit radix, μs | Raw decision | Including decision, μs |
|---|---:|---:|---|---:|
| 0 | 90.5 | **79.5** | Counting | 89.0 |
| 0xc0000000 | 89.5 | **81.0** | 11-bit radix | 82.0 |

The measured winner stayed the same while the selector flipped. This development counterexample was excluded from holdouts. A more expressive observation language can learn correlations that fail to transfer.

## 2. Memory and error correction before freezing

[Stage two](../../tools/raw42/evolve.py) reused training times and reproduced the exact code, thresholds, directions and decisions of the earlier winners. [Bank](../../tools/raw42/circuit.h) adds two 512-bit tables for occurrence and parity history. Each read covers consecutive keys. Previous state can affect the next location, allowing repetition, collisions and locality to emerge without dedicated statistics.

Each representation used random and corrective (`+`) search. The latter starts with 96 random programs, then allocates 96 proposals according to misselection cost, reranking on costly branches. Every third proposal starts fresh. Others splice fragments from strong candidates. Up to 12 distinct root partitions may take another observation. Each child needs at least four cases. A second read must overcome a 0.04 log-cost penalty or the branch becomes constant.

**Only proposal counts matched at 192.** Duplicates count, and tree refitting costs extra CPU. Task 0 named+ had 187 distinct programs. [Frozen timings](raw-freeze.log) give named and named+ 7.68 and 46.00 ms search CPU, raw and raw+ 17.99 and 59.64 ms, bank and bank+ 11.09 and 33.41 ms. Compute time differed.

The [frozen file](raw-freeze.json) retains all proposals, origins and winners for both tasks. The [transfer run](raw-transfer.json) retrained the same searcher on a third pair with new seeds. Only the method transferred. All six methods chose counting on all 42 training groups for 2.6048× versus left. Always choosing right matched them.

### Failures on fresh arrays

The [generator](../../tools/raw42/blind.py) includes shuffled receipts, page reordering, interleaved retries, sparse fields, periodic sawteeth, short cursor moves and nearest distances. The first 64 bits of the transfer digest supplied the seed. After one warm-up, nine rounds alternated shuffled order and its reverse. C process CPU includes scans, observations, decisions, allocation and sorting. Ratios divide median baseline by median candidate per array, then average geometrically with equal weights. Training uses **fixed left** and held-out evaluation uses **release AUTO**. Do not divide the two columns.

| Policy | Task 0 training estimate | Task 0 holdout | Task 1 training estimate | Task 1 holdout | Transfer holdout |
|---|---:|---:|---:|---:|---:|
| Fixed left | 1.0000 | 1.0017 | 1.0000 | 0.7712 | 0.5367 |
| Fixed right | — | 0.9070 | — | 0.9979 | 1.0080 |
| named | 1.0323 | 0.9315 | 1.0671 | 0.8019 | 0.9124 |
| named+ | 1.0635 | 0.9864 | 1.1568 | 0.9168 | 0.9141 |
| raw | 1.0296 | 0.9990 | 1.0798 | 0.8286 | 0.9179 |
| raw+ | 1.0572 | 0.9778 | 1.1566 | 0.8860 | 0.7650 |
| bank | 1.0632 | **1.0434** | 1.1261 | 0.9398 | 0.9679 |
| bank+ | 1.0667 | 0.9945 | 1.1562 | 0.7304 | 0.9731 |
| Faster action in hindsight, free decision | — | 1.1088 | — | 1.1033 | 1.0378 |

[Holdout records](raw-blind.json) and [individual summaries](raw-blind.log) show the risks behind these averages. Bank won only 4/18 in task 0. Bank+ took 2.164× AUTO time on 98,836 sparse keys in task 1. Transfer raw+ took 3.764× on 113 nearest-distance keys. Even free hindsight selection left only about 4% to 11% average headroom. More expensive observations can consume it.

### Two independent applications

The [application harness](../../tools/raw42/application.py) changed only `order.o` in a temporary kit, verifying identical generated C and generic rank without proven narrow bounds. [Pickup lists and inventory](../../tools/raw42/client.py) require reservation order and newer-first ties respectively. Each process served 14 requests checked independently in Python. One warm-up preceded 8 paired rounds in random then reverse order.

Values are **medians of paired whole-process CPU ratios** of release over candidate. The last column weights both applications equally in a geometric mean. Included are startup, generation, sorting, permutation consumption and output. Build and offline search are separate. [Raw records](raw-app.json) and [logs](raw-app.log) also report wall time, memory and build cost.

| Policy | Pickup | Inventory | Equal-weight speedup |
|---|---:|---:|---:|
| named | 1.047× | 1.039× | 1.043× |
| named+ | 1.157× | 1.004× | **1.078×** |
| raw | 1.038× | 0.999× | 1.018× |
| raw+ | 1.018× | 1.032× | 1.025× |
| bank | 1.151× | 0.999× | 1.072× |
| bank+ | 1.103× | 1.039× | 1.070× |

Original CPU medians were 6,554 and 6,564 μs. Named+ took 5,746 and 6,604 μs, winning 8/8 and 5/8. Ratios of aggregate medians differ from paired estimates. Raw+ achieved just 0.963× on pickup wall time and increased binary size from 74,512 to 91,072 bytes. All six strategies remain available. Best table values were selected after measurement. These applications cannot erase the array failures or establish superiority over hand-designed features.

## 3. Synthesizing actual sorting steps

With little headroom for choosing two old algorithms, stage three changes stable radix sorting itself. The [driver](../../tools/raw42/forge.py) invokes [synthesis and execution](../../tools/raw42/forge.h) only after AUTO enters its radix branch. Existing equal, monotone, insertion and counting paths stay intact. The new search runs dynamic programming on varying bits at each call, independently of the earlier 192 random proposals.

1. **Windows.** The scan already computes `varied = OR(key[i] XOR key[0])`. Zero bits are constant. Fixed windows begin at 0, 11 and 22 and skip constant windows. Synthesis orders varying bits low to high and takes a contiguous span of at most 11 bits per step. Cost `8192 + 2^span` prioritizes fewer passes, then fewer buckets. Three windows cover any 32-bit mask using at most 6,144 buckets. A legality check requires ordered, nonoverlapping windows covering all varying bits. Stable low-to-high scatter preserves complete ordering.
2. **Histograms.** `joint` counts every window in one scan. Permutations leave counts unchanged. Up to 2,048 buckets per window give 24 KiB total static space. Multiple passes also need n temporary 32-bit indices.
3. **Next bucket.** With joint counting, `carry` places the final bucket number in the top 11 bits of each index during the penultimate pass. This avoids indirect key reads on the last pass. Enable only for multiple passes and n ≤ 2²¹. Larger arrays use ordinary indices. The `cover` prefix enables synthesized windows. Each action has an isolated control.

### Frozen selection and the misleading 16/18

The [freeze run](forge-freeze.json) selected `coverCarry` by best geometric mean over seven rounds on task 1's 48 training arrays. The [new generator](../../tools/raw42/sealed.py) used a digest-derived seed for 11 held-out rounds. Both columns divide per-array median times using contemporaneous AUTO. [Training](forge-freeze.log) and [holdout](forge-test.log) summaries retain all seven variants.

| Window and execution | Training speedup | Wins | Holdout speedup | Wins |
|---|---:|---:|---:|---:|
| fixed, separate passes | 0.958× | 2/48 | 0.960× | 1/18 |
| joint, fixed windows and one count scan | 1.030× | 25/48 | 1.044× | 11/18 |
| carry, fixed joint with bucket transfer | 1.075× | 37/48 | **1.137×** | 17/18 |
| cover, synthesized per pass | 1.352× | 30/48 | 0.967× | 2/18 |
| coverJoint, synthesized with joint counts | 1.407× | 33/48 | 1.046× | 11/18 |
| coverCarry, synthesized joint with bucket transfer | **1.509×** | 41/48 | 1.129× | 16/18 |

**Winning 16/18 does not isolate window synthesis.** The [record](forge-test.json) field `routes` lists layouts solved separately for masks, without counting runtime hits. The final `tied`, `decreasing` and `narrow` cases exited directly, used decreasing runs or counted, all bypassing new code. The first 15 covered measurement error, decimal encodings, correlated fields, mixed magnitudes and contacts but all had `0xffffffff` masks. Each needed the same effective 11, 11 and 10 bits. Across those 15, fixed carry achieved 1.156×, coverCarry 1.148× and cover alone 0.952×. The evidence favors joint counting and carrying buckets. Added value from searching boundaries remains unresolved.

### A whole program that distinguishes windows

[Credits](../../tools/raw42/sealed.py) stably orders purchased work by deadline, sums work times and charges by overdue seconds and customer tier. The Python reference builds a calendar of whole seconds and appends tasks in submission order without the tested sorter. All processes served the same 24 requests. Regenerating keys with the frozen seed showed deadlines divisible by 1,000. The low three bits stayed fixed, variation began at bit 3 and ended between 19 and 23. All requests were nonmonotone with span above 8n.

- In 14 requests variation extended to bit 22 or 23. Fixed boundaries required three windows while synthesis used two.
- The remaining 10 needed two passes either way, with possible changes in bucket count. All 24 ran together. Separate gains for the two groups were not measured.

The [harness](../../tools/raw42/forge_app.py) used the original release driver, one verified warm-up per executable and 12 paired rounds with full output checks. [Records](forge-app.json) and [summary](forge-app.log) report whole-process medians with within-round speedups and wins.

| Implementation | CPU μs | Wall μs | CPU vs AUTO | Wall speedup | CPU wins |
|---|---:|---:|---:|---:|---:|
| AUTO | 8,543 | 9,574 | 1.000× | 1.000× | — |
| fixed | 8,627 | 9,711 | 0.994× | 0.994× | 4/12 |
| joint | 8,205 | 9,192 | 1.046× | 1.047× | 11/12 |
| carry | 8,324 | 9,337 | 1.032× | 1.028× | 10/12 |
| cover | 6,177 | 7,273 | 1.391× | 1.332× | 12/12 |
| coverJoint | 6,075 | 7,226 | 1.410× | 1.343× | 11/12 |
| coverCarry | **5,872** | **6,882** | **1.462×** | **1.398×** | **12/12** |

Holding execution fixed and changing windows alone gave paired `fixed / cover` 1.401×, `joint / coverJoint` 1.353× and `carry / coverCarry` 1.428×. With synthesized windows fixed, `coverJoint / coverCarry` gave 1.037×. Repacking windows drove the gain here. Release and full variants had median peak RSS of 2,816 and 2,848 KiB and binaries of 74,512 and 74,576 bytes. Runtime includes planning, allocation and bucket transfer. Offline compilation of the experimental object took 92,357 μs CPU. The original object was prebuilt. Single application builds took 104,208 and 102,681 μs CPU, insufficient to estimate long-term cost.

## Correctness review

The original timer checked the final permutation after batch repetition, allowing reused storage to mask missed writes. The [independent review](../../tools/raw42/recheck.py) resets all indices to `UINT32_MAX` before each call, checks keys remain unchanged and compares bytewise with full stable Python sorting. This untimed check first verifies digests linking frozen code, generators and records. It does no refitting.

- The [log](raw-recheck.log) covers 132 training, 48 held-out and 2 shifted arrays for three selector tasks with 9 implementations each. Synthesis covers another 48 training and 18 held-out arrays with 7 variants each.
- 16,384 varying masks produced 4,518 distinct layouts. A further 256 arrays covered empty, monotone, tied and random inputs.
- Lengths 2,097,151, 2,097,152 and 2,097,153 crossed two and three passes, fixed and synthesized windows and both tie orders. Large arrays checked guard values, key preservation, index range and uniqueness, total order and tie direction. Bucket transfer must stop just above the limit.

Follow-up studies of [working during generation](live.md) and [independent synthesis](offline.md) report results separately.

## Reproduction

At the research root, recalculate stored results with Python assertions enabled. The last command uses a C compiler in a temporary directory to rebuild untimed checks.

```sh
R=tools/raw42
E=evidence/v42
(cd "$R" && shasum -a 256 -c ../../evidence/v42/raw-blind.sha256)
shasum -a 256 -c "$E/forge-freeze.sha256"
python3 -B "$R/evolve.py" report "$E/raw-blind.json"
python3 -B "$R/application.py" --read "$E/raw-app.json"
python3 -B "$R/forge.py" report "$E/forge-freeze.json" "$E/forge-test.json"
python3 -B "$R/forge_app.py" report "$E/forge-app.json"
python3 -B "$R/recheck.py"
```

Recalculate the 15 full-width masks and direct application ablations, then rebuild 24 deadline arrays from the archived seed to verify active windows. Bit indices start at zero and upper limits are exclusive.

```sh
python3 -B - <<'PY'
from collections import Counter
from pathlib import Path
from statistics import geometric_mean, median
import json, random
root = Path('evidence/v42')
t = json.loads((root/'forge-test.json').read_text())['measurement']
assert [x[0] for x in t['cases'][15:]] == ['tied', 'decreasing', 'narrow']
assert all(mask == 0xffffffff for mask, route in t['routes'][:15])
for label in ('carry', 'coverCarry', 'cover'):
    print(label, geometric_mean(median(x)/median(y) for x, y in
          zip(t['ns']['auto'][:15], t['ns'][label][:15], strict=True)))
app = json.loads((root/'forge-app.json').read_text())
for a, b in [('fixed','cover'), ('joint','coverJoint'), ('carry','coverCarry'),
             ('coverJoint','coverCarry')]:
    xs, ys = (app['variants'][k]['runs'] for k in (a, b))
    print(a, b, median(x['cpu_us']/y['cpu_us'] for x, y in zip(xs, ys, strict=True)))
rng = random.Random(app['seed'])
counts = Counter()
for _ in range(app['count']):
    x, n = rng.getrandbits(32) | 1, rng.randint(9203, 78913)
    horizon = n * rng.randint(69, 142) // 1000
    varied, low, high, up, down = 0, 1 << 32, 0, True, True
    for i in range(n):
        x = (x ^ (x << 13)) & 0xffffffff
        x ^= x >> 17
        x = (x ^ (x << 5)) & 0xffffffff
        key = (1 + x % horizon) * 1000
        if not i:
            first = key
        else:
            up &= key >= last
            down &= key <= last
        low, high, last = min(key, low), max(key, high), key
        varied |= first ^ key
    p = varied.bit_length()
    assert not (up or down) and high - low + 1 > 8*n
    assert varied == (1 << p) - 8
    counts[3, p] += 1
print(counts)
PY
```

For fresh timings build the host kit first and use a new output directory. Original holdout seeds derive from frozen digests. Retiming changes those digests. For the same inputs substitute archived freeze and transfer files in holdout and application commands.

```sh
make -s -j1 kit
R=tools/raw42
D=$(mktemp -d)
python3 -B "$R/lab.py" "$D/raw-first.json"
python3 -B "$R/evolve.py" freeze "$D/raw-first.json" "$D/raw-freeze.json"
python3 -B "$R/shift.py" evidence/v42/raw-freeze.json "$D/raw-shift.json"
python3 -B "$R/evolve.py" transfer "$D/raw-freeze.json" "$D/raw-transfer.json"
python3 -B "$R/evolve.py" test "$D/raw-freeze.json" "$D/raw-blind.json" \
    --transfer "$D/raw-transfer.json"
nice -n 15 python3 -B "$R/application.py" --frozen "$D/raw-freeze.json" --out "$D/raw-app.json"
python3 -B "$R/forge.py" freeze "$D/forge-freeze.json"
python3 -B "$R/forge.py" test "$D/forge-test.json" "$D/forge-freeze.json"
python3 -B "$R/forge_app.py" "$D/forge-freeze.json" "$D/forge-app.json"
```

The translation case always uses the archived winner and asserts a changed decision. A newly trained winner may require another distinguishing input.
