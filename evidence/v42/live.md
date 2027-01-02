# Reusing ranking work while keys are generated

**Research only. Excluded from Goodboy 0.4.2 and CompilerBench scoring.** In an independent race scoring application, keeping histograms built during generation beat discarding and rebuilding them by **1.103×**. Compared with tracking changing bits first and counting only after generation, speedup was **0.997×**. Reuse and early collection are separate decisions.

## What survives a change of plan?

In [earlier work](discovery.md) `coverCarry` starts with a complete key array. It scans changing bits, selects one to three windows of up to 11 bits from low to high, builds all histograms in one pass and scatters indices stably for each window.

Here [generation incorporates observation](../../tools/raw42/live_body.h). With fewer than 256 items or a proven upper bound at most 65,536, use the [existing paths](../../runtime/proven_rank.h) including fused narrow counting. Otherwise generate 64 keys. A monotone or constant prefix, or a span at most both 262,144 and eight times array length, sends the remaining generation into general sorting. The prefix decides whether to try. It gives no guarantee on later keys.

Compare [each new key](../../tools/raw42/live.h) with the first. If differences extend outside current windows, [repartition](../../tools/raw42/live.c) before counting the new key. Recover earlier counts according to overlap.

- **No old window.** The new window was constant throughout the prefix. Put the prefix length in the first key's bucket.
- **One old window.** Remap and combine old histogram buckets, taking constant bits from the first key.
- **Several old windows.** Separate counts lose joint distributions. The two-bit samples `00,11` and `01,10` have one zero and one one per bit yet differ completely as pairs. Reread the stored prefix only for affected windows.

Among equal-pass plans, `resume` minimizes windows requiring a prefix reread, then bucket count. It never predicts later keys or reruns user generation code.

| Control | During generation | Newly varying bits | At finish |
|---|---|---|---|
| `watch` | Track windows | Repartition | Count full array |
| `discard` | Maintain histograms | Reuse where possible | Discard counts and rescan |
| `restart` | Maintain histograms | Reread prefix for all new windows | Keep counts |
| `resume` | Maintain histograms | Reread only unrecoverable windows | Keep counts |
| `replan` | Maintain histograms | Ignore reuse cost in partitioning, then try reuse | Keep counts |

The [driver](../../tools/raw42/live.py) verified identical final windows on each local case for the first four variants under one partition rule. `coverCarry` selects once from the complete array without prefix checks or adjustment.

## Local arrays measure work only

The `trace` in [development](live-first.json) and [post-freeze](live-test.json) records simulates production order on existing arrays and checks every key and permutation. Rows include cases taking the new path. Rereads and reuse count one old key's contribution to one new window. A key can count several times. Final rescans count keys read, possibly for several windows per pass. These units cannot be added.

| Inputs | Active | Repartitions | `restart` rereads | `resume` rereads | `resume` reused | Final keys rescanned by `watch` or `discard` |
|---|---:|---:|---:|---:|---:|---:|
| Development | 18/22 | 36 | 1,588,596 | 11,196 | 1,577,400 | 390,258 |
| After freeze | 13/20 | 15 | 1,514,202 | 0 | 1,514,202 | 669,870 |

In independent `flag0` only the last of 13,688 keys introduced bit 30. Both prior windows stayed and the third held that bit alone, recovering 41,061 contributions for 13,687 preceding keys. Development case `late2` at length 13,101 required two adjustments, reusing 49,127 contributions but rereading 9,826. After freezing, `replan` also reread 71,630. Partition choice affects reuse.

On active cases `resume` eliminated a final counting pass in both sets. Prefix checks and per-key tests replaced the separate full changing-bit scan of `coverCarry`. **All keys still have to be generated and stored.** Activation revisits the first 64 keys, then updates windows per key and clears, merges or copies buckets on repartition. Computing offsets and stably scattering indices remain necessary. Multiple passes need n temporary indices. The [executor](../../tools/raw42/forge.h) carries next-pass bucket numbers only for indices fitting 21 bits. Each histogram set reserves 24 KiB with an equal-sized temporary during changes. Saved contributions cannot directly predict time.

## Paired whole-program comparison

The [runner](../../tools/raw42/forge_app.py) compiled two ordinary programs with temporary kits. [Development credits](../../tools/raw42/sealed.py) orders render jobs by deadline and computes late fees. [Independent places](../../tools/raw42/unseen.py) ranks by division and finish time and scores clubs. Each process handled 24 requests against a Python reference. After one warm-up per version, pairs of rounds used random order then its reverse. macOS ARM64 totals include startup, input, generation, ranking, permutation consumption and output. Builds are separate. Local work counters were off.

Each cell is the median of **control time divided by `resume` time** in each round. Parentheses count `resume` wins. Ratios below 1 indicate a slowdown. Values use direct paired measurements rather than quotients of aggregates normalized to AUTO.

| Control | credits CPU | credits wall | places CPU | places wall |
|---|---:|---:|---:|---:|
| `discard` | **1.064× (8/10)** | 1.033× (8/10) | **1.103× (12/12)** | 1.073× (12/12) |
| `watch` | 1.040× (8/10) | 1.022× (6/10) | 0.997× (6/12) | 0.989× (5/12) |
| `coverCarry` | 1.062× (9/10) | 1.034× (9/10) | 0.9997× (6/12) | 1.003× (8/12) |
| `restart` | 0.975× (4/10) | 0.969× (4/10) | 1.005× (8/12) | 1.016× (7/12) |
| `replan` | 0.991× (4/10) | 0.993× (5/10) | 0.996× (6/12) | 1.007× (6/12) |
| Release AUTO | 1.564× (10/10) | 1.482× (10/10) | 1.245× (12/12) | 1.207× (12/12) |

The closest single-factor control is `discard`. Both paths pay the counting and adjustment cost, and reuse beats rebuilding. Against `watch`, the full cost of counting early erases the independent program's gain. Against `restart` the development program actually lost 6/10 CPU rounds. Fewer local reads give no guarantee of similar window changes in real applications.

[Development](live-first.log) and [independent](live-test.log) logs include resource costs. Independent `resume` and `coverCarry` median process CPU was 6,603 and 6,575.5 μs, binaries 91,328 and 74,576 bytes and median peak RSS 2,912 and 2,896 KiB. Gains over release include earlier ranking changes. The results support reusing existing histograms but do not justify maintaining them early by default.

## Reproduction

[Independent checks](../../tools/raw42/live_check.py) compiled five generated headers alongside the generated sorter with Clang ASan and UBSan. After initializing indices to invalid values, Python verified every key, stable permutation and final generator state. Each argument evaluated once and each index appeared once in order. Running 22 development, 20 independent and 207 additional cases in both tie directions gave [2,490 successful calls](live-check.log). Coverage included empty, monotone, duplicate, final range changes, both narrow counting fusions and proven upper bounds 65,536 and 65,537.

Recalculate stored results and run untimed checks from repository root.

```sh
shasum -a 256 -c evidence/v42/live-freeze.sha256
python3 -B tools/raw42/live.py report evidence/v42/live-first.json
python3 -B tools/raw42/live.py report evidence/v42/live-test.json
nice -n 15 python3 -B tools/raw42/live_check.py
python3 -B - <<'PY'
import json
from statistics import median
for part in ('first', 'test'):
    with open('evidence/v42/live-' + part + '.json') as f:
        app = json.load(f)['app']
    pairs = app['variants']
    for name in ('discard', 'watch', 'coverCarry', 'restart', 'replan', 'auto'):
        print(app['name'], name, end=' ')
        for k in ('cpu_us', 'wall_ns'):
            ratios = [a[k] / b[k] for a, b in zip(
                pairs[name]['runs'], pairs['resume']['runs'], strict=True)]
            print(f'{median(ratios):.4f}x {sum(x > 1 for x in ratios)}/{len(ratios)}', end=' ')
        print()
PY
```

For fresh timings use a new output directory. The independent seed comes from the [frozen digest](live-freeze.sha256). The last command keeps the archived inputs. Substituting a new `first.json` changes the input set.

```sh
make -s -j1 kit
D=$(mktemp -d)
nice -n 15 python3 -B tools/raw42/live.py freeze "$D/first.json"
nice -n 15 python3 -B tools/raw42/live.py test "$D/test.json" evidence/v42/live-first.json
```
