# Goodboy 0.4 competition study

This local Linux ARM64 rehearsal compared 0.4.0-dev with the public 0.3.0 [Goodboy sources](https://github.com/catoncat/goodboy/tree/325b281cab5050e1462957d8e2158fa9d59aa315) and [CompilerBench PR #47 entry](https://github.com/CompilerBench/leaderboards/pull/47/commits/23870568f5d6d1ff612b619ea783ce6b9dfac0b9).

## Language and entry

| Coverage | Public 0.3 | Local 0.4 |
|---|---:|---:|
| Checked tasks | 2 / 24 | 24 / 24 |
| Compatibility tasks | 22 / 24 | 0 / 24 |
| Checked variants | 1 / 8 | 8 / 8 |

The other 22 tasks joined mix and sort in the checked language. Ordinary programs, jobs, helpers and variants use one set of rules. `make typed-jobs` runs `check --typed` on the regular entry and the eight replacements with CC set to a nonexistent path. Strict checking rejects compatibility files. Executables still use a C11 backend, libtcc for Linux development and GCC, assembler and static musl for releases.

The [reference](../../LANGUAGE.md), [statistics example](../../examples/summary.boy) and [ASCII filter](../../examples/upper.boy) illustrate floats, methods, buffers and fixed-length bytes. Matrix multiplication, grids, compression, hashing and containers use native library code. See [typed bindings](../../compiler/interfaces.h) for callable interfaces. The standalone kit excludes tasks, seeds, answers, precompiled objects and timers.

## Three rounds on one machine

Goodboy 0.4 won 18 of 20 timed tasks against TAS 7, losing VM and bigint. TAS took **1.925×** as long on upstream Peak. Excluding Life, the largest gain, the geometric mean ratio of the other 19 task medians was **1.706**.

| Metric | Goodboy 0.3 | Goodboy 0.4 | TAS 7.114.514 |
|---|---:|---:|---:|
| Grouped Peak, μs, lower is better | 1767.41 | 1758.87 | 3386.39 |
| Geometric mean of 20 task medians, μs | 1737.34 | 1775.60 | 3537.73 |
| Task medians below 1 ms | 5 | 5 | 0 |
| Startup, μs | 326 | 246 | 193 |
| 11 development iterations, ms | 144.73 | 238.85 | 1465.91 |
| Source tokens | 6308 | 7671 | 10033 |
| Changed tokens | 434 | 598 | 479 |
| Local three-way score without disk | 58.8 | 55.6 | 35.6 |

The [upstream output](contest.log) labels both entries Goodboy. The public goodbase has 6308 tokens and local checked goodboy 7671. Scores depend on field size, hardware and available metrics. Compare [raw measurements](contest.json) with the [recalculation](report.log). All nine runs completed without errors. The [TAS PR record](../v3/tas7.json) confirmed 480 public answers, five rule files, TAS sources and toolchain identity.

Five submillisecond tasks in 0.4 were Life 117 μs, trees 314 μs, matrix 404 μs, sort 794 μs and digest 858 μs. Peak remained above one millisecond. The versions differed by about 0.5% and aggregation order could reverse their ranking. Geometric mean speedups over 0.3 for individual rounds were 1.001, 1.040 and 0.775. No stable runtime advantage emerged. The clear regression was a roughly 65% longer development cycle, slower in all three rounds.

## Resampling after freeze

The Linux release binary's SHA-256 seeded two new sizes for each of 20 tasks, four fresh seeds per size. A separate depth cap bounded exponential tree growth. Both binaries matched upstream reference answers on all 160 requests. Three rounds per group alternated order and processed every request at least once, targeting 70 ms. Values aggregate 40 paired groups geometrically.

| Input set | 0.4 wins over TAS | TAS time / 0.4 time |
|---|---:|---:|
| Small | 17 / 20 | 1.613 |
| Large | 17 / 20 | 1.715 |
| Combined | 34 / 40 | 1.664 |

Losses were mix and lru at both sizes, small snapshots and large bigint. All four mix and lru gaps were about 1% or less. VM won both new sizes despite losing at match size. See [inputs and answers](fresh-cases.json), [raw timings](fresh.json) and [group medians](fresh.log). This short test uses different sampling rules from upstream.

```sh
python3 -B tools/v3_blind.py --out evidence/v4/fresh.json
python3 -B tools/v4_holdout.py --upstream "$UPSTREAM" --clock "$CLOCK" \
  --programs "$APP04" "$APPTAS" --directory /tmp/goodboy-fresh
```

The second command reproduces inputs for the same release file. Set CLOCK to the timer built with `cc -O2 "$UPSTREAM/engine/clock.c"`. APP04 and APPTAS should point to release executables with different filenames.

## Initial entry decision

Retain public 0.3 for the first submission. Runtime was close. Version 0.4 checked every task but required 21.6% more source tokens, 37.8% more edits and much longer development cycles. TAS still led on startup and toolchain size.

The projection multiplied [single-round TAS 7 PR measurements](../v3/tas7.json) by **per-metric ratios** of local time and memory, then approximated disk from file size differences. Each scenario inserted one Goodboy version into the [33-language historical snapshot](../field.json) from [this official run](https://github.com/CompilerBench/leaderboards/actions/runs/53102727553) and replaced TAS with TAS 7. The [script](../../tools/v4_report.py) reproduced the old scores and ranks before recomputing weights per scenario.

| Scenario | Goodboy | TAS | Margin |
|---|---:|---:|---:|
| 0.3, local ratios | 83.00 | 80.56 | +2.45 |
| 0.4, local ratios | 82.37 | 80.60 | +1.77 |
| 0.4 development, startup and runtime each 50% longer | 80.85 | 80.70 | +0.15 |
| 0.4 all three times doubled | 79.59 | 80.78 | −1.19 |

Margins were rounded independently. Assumptions include transferable M4 and Neoverse N2 ratios, comparable system overhead and representative single-round TAS data. [Application and toolchain bytes](sizes.json) omit official container layers and shared files. For 0.3 the calculation substituted the equivalent GCC archive size for its expanded directory. Actual standings could reverse these projections.

## Next bottleneck

A [separate development experiment](builds.json) changed mix constants in random order and checked each executable against independent Python results. These are median process CPU times across 16 builds after one warm-up. C generation and complete builds ran separately. Times cannot be added and exclude application launch and test latency.

| Version | C generation | Full development build | Generated C bytes |
|---|---:|---:|---:|
| 0.3 | 1.443 ms | 6.580 ms | 25036 |
| 0.4 | 2.708 ms | 9.760 ms | 53679 |

The [comparison](../../tools/v4_build.py) suggests fewer frontend temporaries and less formatting, but frontend time alone cannot explain the gap. Sending one checked module through alternative development paths would separate C parsing, code generation and linking while keeping releases unchanged.

[Independent installation checks](linux-rebuild.log) found compressed and expanded toolchains produced identical 145056-byte Linux releases with SHA-256 `7fd66490af6495a91cdbe23b49ed9de302827ee6d39bdca35d4955bd83175a90`. Execution requires ARM64 with ARMv8 crypto extensions.

## Experiments

- [Sieve, trees and floating point](numbers.md) independently recalculated 32 trajectories, comparing 36 doubles each. Trees generate by level and aggregate subtrees bottom up.
- [Collections and snapshots](data.md) use creation order for visibility under insertions without deletion. For 10,000 inserts, initial array payload fell from 2440012 to 160060 bytes, excluding process and allocator overhead.
- [Compiler and text ablations](ablation.md) examine recursive memory reclamation, words that need no slices and single-allocation byte strings.
- [Text](text.md), [four-byte scanning](parse4.md) and [VM counterexamples](vm4.md) include positive and negative results. Expressions reparse the original text each round and the VM executes real instructions.
- [Files, codecs and big integers](library.md) cover handle errors, invalid input, empty data and dynamic growth. [Frontend work](emit.md) preserves evaluation order with side effects.

## Correctness and reproduction

| Evidence | Coverage |
|---|---|
| [Public kit](public-03-check.log), [entry](public-03-review.md), [upstream tests](public-03-upstream.log) | Downloaded and rebuilt the public version. Of 106 upstream tests, 97 passed and 9 skipped for missing website or score data. |
| [Standalone source kit](kit-test.log) | Clean directory, development and release. Semantics, diagnostics, recursion, floats, byte strings, files, collections and text. |
| [Local frozen binary](final-host.log) | 24 ordinary and 24 changed examples, 24 incorrect expectations, type and bounds checks, 480 public answers, 402 extra answers and 131 extra changed answers. |
| [Language sanitizers](checked-sanitize.log), [entry sanitizers](arena-sanitize.log) | Compiler, standard library and generated local programs under ASan and UBSan. Linux matches used uninstrumented toolchains. |

```sh
make -j2 test NUMBERS=evidence/v3/v7.json
python3 -B tools/holdout.py "$UPSTREAM"
UPSTREAM="$UPSTREAM" sh tools/sanitize.sh
sh tools/checked_sanitize.sh
python3 -B tools/v4_report.py
python3 -B tools/emit4_jobs.py --read evidence/v4/final-emit
shasum -a 256 -c evidence/v4/sources.sha256
```

Run the preceding commands in the research tree. UPSTREAM points to a trusted local copy of [upstream](https://github.com/CompilerBench/leaderboards/tree/af68be65dc8c6c26fb24a72fa58728bf2f89d241). The [PR #47 engine](https://github.com/CompilerBench/leaderboards/pull/47) registers .boy comments only. Five rule digests matched the [TAS 7 single-round log](../v3/tas7.json). The TAS entry came from [PR #44](https://github.com/CompilerBench/leaderboards/pull/44/commits/ff841871e12fa192eddb02b0c8eaf43127feda46) and its archive passed the Dockerfile SHA-256 check.

Run the following match from that checkout. In the temporary tree, goodbase copies the public PR #47 directory, goodboy comes from the research kit and tas from PR #44. Set all three tool paths to the corresponding executables.

```sh
PYTHON_CPU_COUNT=2 python3 -B arena.py fight goodboy goodbase tas --rounds 3 --all-must-show \
  --tool "goodboy-native:goodboy=$GOODBOY04" --tool "goodbase-native:goodboy=$GOODBOY03" \
  --tool "tas-tas:tas=$TAS7" --out /tmp/goodboy-compare.json
```

Debian 13 ARM64 VM on Apple M4, two virtual CPUs and 1 GiB RAM, without official Docker scoring. Both installations used `GOODBOY_PACK=0` to avoid unpacking the optimizer on each release. This affects installed size and release builds while preserving the development path. Upstream measures each hot task for at least a second, taking the median from the second half. Peak computes a geometric mean over four tasks per group per round, the median over three rounds per group and the geometric mean over five groups. Task wins use individual three-round medians. Source size, development, startup, runtime, memory and disk all affect scores.

[PR checks](https://github.com/CompilerBench/leaderboards/blob/main/CONTRIBUTING.md) are separate from scoring. Only 15 official rounds after merge determine the final result.
