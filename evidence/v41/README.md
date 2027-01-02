# Goodboy 0.4.1, 0.3 and TAS 7 on one machine

**Release 0.4.1 updated [PR #47](https://github.com/CompilerBench/leaderboards/pull/47).** It beat both competitors on grouped Peak but trailed 0.3 overall. Five tasks finished below a millisecond. The local three-way simulation lacks official Docker disk measurements and cannot establish a leaderboard rank.

## Three full rounds

| Same Linux ARM64 VM | Goodboy 0.3.0 | Goodboy 0.4.1 | TAS 7.114.514 |
|---|---:|---:|---:|
| Overall score, higher is better | 58.9 | 55.7 | 35.4 |
| Grouped Peak, μs | 1806.20 | 1596.74 | 3517.47 |
| Geometric mean of 20 task medians, μs | 1872.22 | 1664.03 | 3586.66 |
| Development, one clean build and ten edits, ms | 159.58 | 287.69 | 1539.52 |
| Startup, μs | 317 | 293 | 246 |
| VM, μs | 5014.94 | 2953.65 | 5917.54 |
| Big integers, μs | 7780.88 | 3082.96 | 5717.25 |
| Tasks below 1000 μs | 6 | 5 | 0 |
| Source tokens | 6308 | 8072 | 10033 |
| Change tokens | 434 | 518 | 479 |

[Upstream output](contest.log), [raw records](contest.json) and [independent recalculation](report.log) preserve all rounds. Token counts identify the two Goodboy entries. All entrants finished three rounds. The 480 answers matched the pinned [TAS 7 control](../v3/tas7.json). Each side received 50 points for missing disk data.

- Version 0.4.1 beat TAS 7 in 19 tasks, losing only LRU. TAS took 2.203× as long on grouped Peak. Removing Life, the largest gain, left a geometric mean ratio of 1.870× over 19 tasks.
- Against 0.3, Peak fell 11.6% and 14 tasks were faster. Individual rounds had geometric mean speedups of 0.989, 1.740 and 1.104. Large variation limits repeatability.
- Life took 138 μs, trees 398 μs, matrix 534 μs, sort 592 μs and digest 848 μs. Grouped Peak needed another 37.4% reduction to reach one millisecond.
- With release digests as seeds, [new seeds and sizes](fresh.log) covered 40 groups across 20 tasks. Both programs answered all [160 new requests](fresh-cases.json) correctly. Version 0.4.1 won 38 groups at a geometric mean 1.899× and lost small mix and large LRU. The [three short rounds](fresh.json) targeted 70 ms per group.

## Development latency

The full match recorded a 224.2 ms ninth wait in round one and a 157.3 ms first build in round three. Median post-edit waits by round were 13.12, 13.86 and 12.83 ms. Either spike could affect the total and both remain in the data. Low-priority kit tests overlapped round one, but the records do not establish a cause.

[Nine further rounds](loops41.log) isolated development. Each rebuilt three workspaces with one clean build and ten edits per version. Upstream edited source and corresponding tests. Projects waited concurrently for timestamps outside the timer. Timed versions rotated serially, including compilation, all unit tests and 24 real executions. See the [script](../../tools/loops41.py) and [297 timings](loops41.json).

| Nine-round median, ms | 0.3.0 | Frozen 0.4.0-dev | 0.4.1 |
|---|---:|---:|---:|
| All 11 iterations | 153.45 | 241.84 | 152.91 |
| First build and run | 13.32 | 20.51 | 19.15 |
| Post-edit build and run | 13.68 | 21.34 | 13.12 |

Version 0.4.1 beat 0.4 in every round with median paired speedup 1.583. It narrowly beat 0.3 in seven rounds and still took longer for the first build. The slowest of 99 iterations took 43.50 ms. The earlier spikes did not recur.

**Sensitivity.** Replacing only the two Goodboy development totals with these medians gives 58.038 for 0.3 and 58.011 for 0.4.1. There is no evidence of an overall reversal. The [script](../../tools/v41_report.py) also models a historical 33-language field with one TAS round. Disk uses differences in [toolchain and application bytes](sizes.json). Without official image layer data these scenarios cannot forecast the ranking.

### Compiler only

Using the [rebuilt public toolchain](public-verify.log), each iteration changed an integer, compiled and checked the result independently. Values are median subprocess CPU μs over 16 iterations after one warm-up, separate from end-to-end development timings.

| Comparison | Baseline | 0.4.1 |
|---|---:|---:|
| Frozen 0.4 sources, frontend C emission | 2507.5 | 1857.0 |
| Frozen 0.4 sources, full post-edit build | 9090.0 | 3783.0 |
| Respective 0.3 and 0.4.1 entries, full post-edit build | 6361.0 | 4481.5 |
| Independent two-file CLI, 0.4.1 clean vs post-edit build | 3614.0 | 1778.5 |

[Fixed sources](ab-final.json) and [respective entries](published-build.json) used one comparison script, with v03 denoting baseline and v04 candidate. A separate [program](../../tools/native41.py) changed quantities, prices and shipping across two files, winning all 16 pairs. Checks confirmed object reuse, then a change from addition to subtraction forced regeneration. The final build cleared the cache. See [records](native41.json).

### Post-release candidates

LRU alone lost to TAS. Two variants preloaded the oldest node's successor before deciding between hit and eviction and read the tail before or after relinking. Each passed 768,000 operations. [Public-size checks](cache41.log) gained about 4% to 5% paired, but reading the tail early dropped to 79% speed on repeated keys. Reading it late won 3/6 ordinary and 5/6 expiry groups on [new distributions](cache41-fresh.log). The [experimental tool](../../tools/cache41.py) retains both variants. The release and PR exclude them.

## Version and limits

The [0.4.1 source](https://github.com/catoncat/goodboy/tree/18e4e94037383b10b6756e9bb3e1be7711f5b51e) and [release](https://github.com/catoncat/goodboy/releases/tag/v0.4.1) provide the standalone toolchain. Goodboy checks all 24 tasks, 8 variants and shared helpers. The former C job syntax and parser were removed. Jobs and CLI programs share name resolution, typing and evaluation. The library includes native C and releases still use GCC with static musl.

The [CompilerBench change](https://github.com/CompilerBench/leaderboards/pull/47/commits/c918e5ffd940ac5227b6d2df4a5f29bb45b4b888) pins the installer to a commit and checks the GitHub source archive SHA-256. All 93 files in the standalone language, examples and tests matched the release commit byte for byte. The research package also holds experiments, entries and measurements.

## Counterexamples and choices

- **Compilation.** Integer edits can leave machine instructions unchanged. Development type checking separates literal values from use sites. All files are checked. Reuse of a neighboring relocatable `.gbo` requires matching generated code and toolchain identity. Changes affecting a recurrence, range proof or expression shape recompile when code changes. Each link uses current constants. Release builds retain full constant optimization. The [expression ablation](emit.md) fixed 25 original files. [Cross-file tests](../../tests/incremental41.py) cover signatures, operand swaps, bounds and availability of the last valid executable after an error.
- **VM.** The [first fusion](vm-linux-first.log) helped Clang on M4 but gave just 1.003× paired on Linux GCC. The second treats jump targets as boundaries, folds adjacent fetches into consumers inside blocks and still accesses the physical stack when needed. Dispatches per loop fell from 29 to 12. See the [same-compiler comparison](vm-linux-block.log) and [interpreter design](vm.md). A third approach put more values into temporaries, avoiding physical pushes for the public program. Although [further tests](variants.log) found it faster, the [stack-machine requirement](https://github.com/CompilerBench/leaderboards/blob/af68be65dc8c6c26fb24a72fa58728bf2f89d241/docs/JOBS.md) favored the second. Both builds and sanitizer checks passed 56 programs and 546 answers.
- **Big integers.** The [multiplication study](big.md) varied operand proportions at fixed product of limb counts. Balanced inputs benefit from divide and conquer. Uneven inputs can lose more to padding. Actual lengths select four-row convolution or divide and conquer. Tests compared 1,820 decimal strings digit for digit, up to 32,808 digits.
- **Source.** [Controlled time and memory experiments](expression.md) compared CSV, expression and Markdown implementations. Each reduced change size. The stack machine required more assembly logic. Match records give final token counts.

## Reproduction

Run these commands from the original 0.4.1 research archive. The [source manifest](sources.sha256) identifies that snapshot and will report differences in a newer checkout. Set `UPSTREAM` to a local copy of the benchmark pull request. Language tests and experiments require Python 3.11 or later. The match engine has its own Python requirements.

```sh
make -sj1 test example NUMBERS=evidence/v3/v7.json
python3 -B tools/holdout.py "$UPSTREAM"
UPSTREAM="$UPSTREAM" sh tools/sanitize.sh
sh tools/checked_sanitize.sh
python3 -B tests/vm3.py --sanitize
python3 -B tests/big41.py --sanitize
python3 -B tools/v4_pairs.py --read evidence/v41/hot.json
python3 -B tools/v41_report.py
shasum -a 256 -c evidence/v41/sources.sha256
```

Local matches ran on a Debian trixie ARM64 VM on Apple M4 with two CPUs and 1 GiB RAM using the [original PR engine](https://github.com/CompilerBench/leaderboards/tree/23870568f5d6d1ff612b619ea783ce6b9dfac0b9). Keep the original entry as goodbase, install the new entry as goodboy and use the [TAS 7.114.514 entry](https://github.com/CompilerBench/leaderboards/tree/ff841871e12fa192eddb02b0c8eaf43127feda46/fighters/tas). Only tool paths changed. TAS was pinned for this study. No current online ranking follows.

```sh
PYTHON_CPU_COUNT=2 python3 -B arena.py fight goodbase goodboy tas --rounds 3 --all-must-show \
  --tool "goodbase-native:goodboy=$GOODBOY03" --tool "goodboy-native:goodboy=$GOODBOY041" \
  --tool "tas-tas:tas=$TAS7" --out /tmp/goodboy-compare.json
```

Version 0.3 installed GCC unpacked. Version 0.4.1 used default compression, adding unpacking time to release builds. The match retains `0.4.1-dev`. Release removed `-dev` and organized documentation and standalone tests while keeping code generation and runtime sources unchanged. Each timed task ran for at least one second using the second-half median. Peak takes each group's four-task geometric mean per round, then each group's median over three rounds, then a geometric mean across five groups. Wins compare individual three-round medians.

### Release verification

The [release record](publish.log) lists the standalone archive and checksum file. The Dockerfile uses a GitHub archive at a fixed commit with SHA-256 `6bc8012218ed8bfd63c8a7f8c78929aa5b64b42e92195e916fdc3b54b457a197`. Its directory prefix differs from the smaller release kit and it includes additional research tools. The rebuilt compiler, shared runtime and release application matched the measured files byte for byte. Entry SHA-256 was `1a3bc0068063aa058deff315337ab48ce4c12a81f64a5b3723addb51a6d7a927`.

[Clean installation](ship.log), [entry and variants](final-host.log), [language sanitizer](checked-sanitize.log) and [entry sanitizer](arena-sanitize.log) tests completed. The [upstream tests](upstream.log) ran 69 checks, passing 60 and skipping 9 without local site or score data. [Workflow verification](ci-check.log) and the [official review tool](entry-review.md) cover the submitted directory.

To remeasure compilation and development, use the 0.3.0, frozen 0.4.0-dev and 0.4.1 kits respectively. GOODBOY040 points to the previous development toolchain. The additional goodprev directory comes from the frozen 0.4.0-dev research archive. Write new data to fresh paths.

```sh
python3 -B tools/native41.py "$GOODBOY041" --out /tmp/cli-edits.json
python3 -B tools/loops41.py --upstream "$UPSTREAM" \
    --kits "goodbase=$GOODBOY03" "goodprev=$GOODBOY040" "goodboy=$GOODBOY041" \
    --out /tmp/loops41.json
python3 -B tools/loops41.py --read evidence/v41/loops41.json
python3 -B tools/cache41.py --read evidence/v41/cache41.csv
python3 -B tools/cache4_blind.py --out evidence/v41/cache41-fresh.json
```
