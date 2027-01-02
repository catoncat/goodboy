# Goodboy 0.3 comparison record

2027-01-01 · Local development version · Debian 13 ARM64 VM on Apple M4 · 2 virtual CPUs, 1 GiB RAM

**Goodboy beat TAS 5 and TAS 7 on this machine. Official results were pending.** The same release executable took 573 and 1,307 μs across sessions. Host load and scheduling affect absolute times, precluding a stable submillisecond claim or direct ratios across sessions.

## Three local rounds using upstream rules

Both sessions ran upstream `arena.py fight --rounds 3 --all-must-show` with identical tasks and timer. Each passed 480 answers and eight variants. The checker rejected one wrong expectation in each of 24 tests, a type error and a bounds error. No rounds failed or were missed. Peak measures warm requests by taking geometric means of four tasks per group, three-round medians per group and a geometric mean over five groups. Task wins compare individual three-round medians.

| Session and version | Peak, µs | Tasks below 1 ms | 11 development iterations, ms | Startup, µs | Source tokens | Change tokens |
|---|---:|---:|---:|---:|---:|---:|
| A · Goodboy 0.3 | 572.59 | 14 | 143.87 | 178 | 6,308 | 434 |
| A · Goodboy 0.2 | 594.31 | 13 | 134.37 | 233 | 6,277 | 431 |
| A · TAS 5 | 1,264.58 | 7 | 860.81 | 171 | 11,550 | 594 |
| A · TAS 6 | 1,325.80 | 6 | 867.50 | 92 | 10,131 | 486 |
| B · Goodboy 0.3 | 1,307.21 | 7 | 144.61 | 171 | 6,308 | 434 |
| B · TAS 7 | 2,492.07 | 0 | 981.24 | 163 | 10,033 | 479 |

- [Session A data](four.json) and [log](four.log) show 19 wins each against TAS 5 and TAS 6, losing lru and mix respectively. Peak dropped 3.7% versus 0.2 despite only 8 task wins. Development took about 7.1% longer. Sort, vm, matrix and nbody improved most. Packaging another toolchain overlapped the third round and all entrants slowed. All samples remain available. Restricting to the first two rounds gives 567.1 µs for 0.3, 591.0 µs for 0.2 and 1,251.4 µs for TAS 5.
- [Session B data](v7.json) and [log](v7.log) match [TAS 7's PR run](tas7.json) on source fingerprints, commands, rules and answers. Goodboy achieved a 1.906× Peak speedup and won 19 tasks, losing nbody. Without Life, the largest win, the other 19 ratios averaged 1.728× geometrically. Other packaging and checks had finished before timing. Upstream calibration also ran much slower than in the first two rounds of A. The cause remains unknown.
- [Four additional alternating rounds](recheck.log) gave geometric mean speedups of 1.025×, 2.170× and 1.880× over 0.2, TAS 5 and TAS 7 respectively, or 1.648× over TAS 7 without Life. Each task and program ran at least 150 ms with all 24 inputs per round, using medians per task. An [earlier test](short.json) processed only 23 TAS 7 shapes inputs once. The rerun required a full pass before stopping. See [raw data](recheck.json).
- [160 frozen new inputs](blind-inputs.json) covered 20 tasks at two sizes with four new seeds per group. Upstream oracle.py computed independent answers. All passed official correctness criteria in three alternating runs per group of at least 70 ms each. Goodboy won 19/20 small and 18/20 large cases with geometric mean speedup **1.750×** over 40 groups. Both lru groups lost and large mix was about 0.1% slower. See [group results](blind.log) and [raw data](blind.json). These were local holdouts.

## Source of the gain

Reordering the same set of keys at fixed length and range reversed the fastest algorithm. [Locality experiments](../locality-final.md) followed. The existing selector already chose the winner at official sizes. The next step was proving properties of the key generator.

The [compiler](../../compiler/affine.h) proves the affine recurrence `f(x) = a*x+b` and output width. For generators without observable side effects, expanding four steps splits a serial recurrence into four independent chains. All keys, sorted indices and final state are materialized. Calls, cross-variable dependencies or incomplete proofs retain original ordering. [Independent tests](../proven3.md) varied coefficients, widths, duplication, lengths and consumers.

[Five ablations](ablation.log) used the same program and generated C, alternating forward and reverse order over eight rounds. Enabling everything produced the exact match binary. The [per-round values](ablation.json) show substantial variation.

| Stable rank of 100,000 items including generation, sorting, reduction and communication | Median µs |
|---|---:|
| Original per-key decisions and serial reduction | 438.46 |
| Proven range only | 607.77 |
| Range and four-stream generation | 314.81 |
| Range and four-stream reduction | 545.83 |
| All changes | 314.35 |

Four-stream generation had the clearest effect. Range alone slowed down. Adding reduction barely changed the median over four-stream generation alone. The speedups do not multiply independently. Ordinary array programs can use this optimization offline.

## Projected scores

The [recalculation](score.txt) reproduced the ranks, selected implementations and one-decimal scores of all 33 languages in the [snapshot](../field.json). Each projection inserted Goodboy with one TAS version, scaling corresponding official TAS time, memory and startup metrics by the local Goodboy/TAS ratios. Source was measured directly. Disk added the local difference in file bytes to TAS's official value. Recomputing weights and all pairings changed TAS 5 from its original 80.9.

| Reference | Projected Goodboy | Projected TAS | Margin | Margin at twice TAS startup time, matching TAS startup memory and Peak |
|---|---:|---:|---:|---:|
| [TAS 5, official 15 rounds](https://compilerbench.github.io/leaderboards/) | 83.55 | 79.84 | +3.71 | +0.84 |
| TAS 5, first two rounds of A only | 83.28 | 79.86 | +3.42 | +0.85 |
| [TAS 6, earlier single PR round](../tas6-summary.json) | 83.37 | 80.70 | +2.67 | +0.44 |
| [TAS 7, new single PR round](https://github.com/CompilerBench/leaderboards/actions/runs/53114277428) | 83.37 | 80.55 | +2.82 | +0.38 |

Goodboy placed first in these four scenarios. The final column preserves development, source, additional memory and disk assumptions. These cannot yield a win probability. Official hardware was Neoverse-N2, memory measurements have a floor and startup and scheduling depend on environment. Installed development files occupied roughly 13.08 MiB for Goodboy 0.3 and 1.02 MiB for TAS 7. Release applications occupied 112,368 and 86,137 bytes respectively. Installation size and startup remain targets.

At the time, the [public toolchain](https://github.com/catoncat/goodboy/tree/0e8d44e83761afd2d81afb4fb260c7828ee7f71f) and [entry PR #47](https://github.com/CompilerBench/leaderboards/pull/47) still used 0.2. Local `--tool` overrides supplied 0.3. The old Dockerfile cannot reproduce this run. [Official procedure](https://github.com/CompilerBench/leaderboards/blob/main/CONTRIBUTING.md#9-open-the-pull-request) uses 15 rounds after merge.

## Cache follow-up after the held-out test

Both lru groups lost to TAS 7. GCC 14 emitted a branch for conditional selection in C. Roughly equal random hits and misses make prediction difficult. An integer mask lets the compiler calculate which node to remove while preserving expiration, capacity, read/write semantics and bounds checks. The follow-up remains separate from all earlier scores.

A [small test](../../tools/cache4.py) checked two expressions against an independent ordered array model for 384 traces and 768,000 operations each. On [Linux GCC](cache4-gcc.log) select gave 1.381× on uniform and 1.417× on TTL accesses but only 0.781× on hot keys. [Apple Clang](cache4-mac.log) gave 0.991× on uniform accesses. The default stayed in place with a separate executable candidate for mixed GCC workloads.

[Six new capacities and lengths after refreezing](cache4-blind.log) used five seeds each and six alternating rounds. Ordinary and TTL versions each won 5/6 groups, averaging 1.277× and 1.248× geometrically. Both lost at capacity 2. Upstream Python verified ordinary inputs. The first extra TTL run stopped because the reference scans linearly per step. An independent ordered map checked against 28 small cases then judged the four TTL groups above capacity 83. Only this follow-up used that model. See [raw results](cache4-blind.json) and [test code](../../tools/cache4_blind.py).

On Debian ARM64, `sh tools/cache4_release.sh build/mixed` builds a separate candidate in a temporary directory without touching the installed toolchain. Recalculate with `python3 -B tools/cache4.py --read evidence/v3/cache4-gcc.csv` and `python3 -B tools/cache4_blind.py --out evidence/v3/cache4-blind.json`.

[Four alternating rounds of three full programs](cache4-all.log) checked 480 answers each. Replacing only cache code reduced lru from 1,664.39 to 1,161.60 µs versus TAS 7 at 1,621.74 µs. Geometric means over 20 tasks were 1,110.71, 1,084.79 and 2,186.58 µs respectively. Layout and scheduling may affect the other 19 tasks. The 2.3% aggregate reduction needs longer measurements. A separate build matched the held-out candidate byte for byte. Neither the long match nor the projections included it. Avoid comparing absolute times across sessions.

## Language and verification

The standalone source kit (local archive, `../../dist/goodboy-0.3.0-dev.tar.gz`) had SHA-256 `cba445bfd7ba21e9c46902773f0dc80351919af9e3733dc4bf90ad90a15c855c`. A clean install reproduced the exact 0.3 executable used in the four-way session. See [Linux checks](linux-check.log). The kit excluded entry code, precomputed answers, weights and machine code. The research tree includes the [full entry](https://github.com/catoncat/goodboy/tree/07f006a5ec3f178271ab9cd0db7403ac6302aa25/fighters/goodboy).

- The [compiler](../../compiler/checked.h) handles typed functions, cross-file declarations, records, arrays, operators and control flow. It checks types and integer operations and emits C11 in left-to-right evaluation order. Pure checked programs support `goodboy check` without a C compiler. Linux development uses libtcc and release uses GCC with static musl.
- Of 24 jobs, [mix](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/fighters/goodboy/jobs/mix.boy) and [sort](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/fighters/goodboy/jobs/sort.boy) used checked syntax. The other 22 used compatibility mode with native pointers and C type semantics. Checked syntax lacked floats in this release. See the [language reference](../../LANGUAGE.md) for current limits.
- The [calculator](../../examples/calc.boy) passed 310 lines in each build mode. Other examples include the [multi-file ledger](../../examples/ledger.boy), [stable ranking](../../examples/standings.boy) and [base conversion](../../examples/numeral.boy). [Clean directory](kit-test.log) and [Linux toolchain](linux-check.log) checks covered 24 independent diagnostics, 8 runtime errors per mode, 12,489 ranking results and 640 recurrences.
- [Checked language](checked-sanitize.log) and entry (local archive, `sanitize.log`) sanitizer tests used ASan and UBSan. The latter covered 402 ordinary inputs, 131 variants and 240 further interpreter answers. The [macOS suite](mac-test.log) included 480 official answers and deliberately incorrect tests.
- [Matrix multiplication](../matrix3.md) permits fused operations only when products are provably exact. A few outliers can waste a scan. The [stack interpreter](../vm3.md) kept two top values on GCC and dropped a batch variant that won on Clang. The [orbital simulation](../orbit3.md) updates positions after their last use and compared all 36 doubles per state. The [cache](../cache3.md) passed 768,000 operations but may regress on hot keys.

The initial Linux test of 8 MiB line input inherited its Python launcher's peak. A [small C parent](../../tools/v3_memory.py) repeated three rounds. Retaining every line peaked at 8,960 KiB versus 640–744 KiB streaming, including reads via functions, rank and fold. The [rerun](rss.log) agrees with [macOS checks](kit-test.log). Objects escaping loops remain owned by their original scope.

## Recalculate and rerun

Run in the research directory with Python 3.11+. The first four commands read local files. Scoring requires neither downloads nor third-party packages.

```sh
python3 -B tools/v3_report.py
python3 -B tools/v3_blind.py --out evidence/v3/blind.json
(cd dist && shasum -a 256 -c goodboy-0.3.0-dev.tar.gz.sha256)
cat evidence/v3/disk.log
make -j2 test NUMBERS=evidence/v3/v7.json
sh tools/checked_sanitize.sh
make research
```

Prepare dependencies in an isolated Debian trixie ARM64 environment using the [installation notes](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/RESEARCH.md#linux-arm64-toolchain). Reproducing 0.3 requires the local override described above. The [PR engine](https://github.com/CompilerBench/leaderboards/tree/06a19dd8a71eca5e241dc6212c5331138fa13129/engine) differs from [upstream](https://github.com/CompilerBench/leaderboards/tree/af68be65dc8c6c26fb24a72fa58728bf2f89d241) only in .boy comment registration. Timing, answers and scoring are unchanged. UPSTREAM points to a clean baseline checkout. TAS_PR denotes [the TAS 7 submission](https://github.com/CompilerBench/leaderboards/tree/ff841871e12fa192eddb02b0c8eaf43127feda46) and TAS7 the absolute compiler path verified against its Dockerfile. Replace entrants only in an isolated directory.

```sh
root=$PWD
lab=$(mktemp -d)
sh tools/kit-linux.sh "$lab/kit"
python3 -B tools/stage.py "$UPSTREAM" "$lab/arena"
mv "$lab/arena/fighters/tas" "$lab/tas5"
cp -R "$TAS_PR/fighters/tas" "$lab/arena/fighters/tas"
cd "$lab/arena"
python3 -B arena.py fight goodboy tas --all-must-show --rounds 3 \
    --tool goodboy-native:goodboy="$lab/kit/goodboy" --tool tas-tas:tas="$TAS7" \
    --out "$lab/measured.json"
cc -O2 engine/clock.c -o "$lab/clock"
"$lab/kit/goodboy" release "$lab/finalapp" fighters/goodboy/jobs/*.boy
(cd fighters/tas && "$TAS7" build --no-pe main.tas -o "$lab/tas7")
cd "$root"
python3 -B tools/v3_blind.py --generate "$UPSTREAM" --out "$lab/cases.json"
python3 -B tools/v3_blind.py --cases "$lab/cases.json" --clock "$lab/clock" \
    --compare "$lab/finalapp" "$lab/tas7" --out "$lab/blind.json"
sh tools/v3_ablation.sh "$lab/kit" fighters/goodboy "$lab/clock" "$lab/measured.json" "$lab/ablation"
python3 -B tools/v3_memory.py "$lab/kit/goodboy" tests/regions.py
```

The four-way match also copied the original 0.2 entry as goodbase and [TAS 6](https://github.com/CompilerBench/leaderboards/tree/c8e8361034731947fb0a5baf09113ff34cd522e0/fighters/tas) as tasnext. TAS 5 retained its name. Each version used its own released toolchain. [four.json](four.json) records fingerprints and order. The [disk script](../../tools/v3_disk.sh) records the VM directory layout and deduplicates by device and inode when counting installed and release bytes. Official Docker filesystem differences require CI.
