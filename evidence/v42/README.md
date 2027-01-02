# Goodboy 0.4.2, Goodboy 0.3 and TAS 7 on the same machine

[Goodboy 0.4.2](https://github.com/catoncat/goodboy/releases/tag/v0.4.2) completed three low-load Linux ARM64 rounds with the public default toolchain. **Grouped Peak was 459.26 μs, LRU was 349.92 μs and the overall score was 57.5.** Peak stayed below 1,000 μs. In every round LRU beat TAS 7 and the overall score exceeded 0.3. The upstream checker accepted all 480 answers across 20 tasks.

**These were local matches.** Two of the three entrants were versions of Goodboy. Without a local Docker image measurement both sides received 50 points for disk. The official field includes just one Goodboy, and the machine, competitors and disk measurements over 15 rounds after merge affect the standings. The low-load replay, high-load run and independent diagnostics remain separate.

## Low-load replay with the public toolchain

| Metric | Goodboy 0.3.0 | Goodboy 0.4.2 | TAS 7.114.514 |
|---|---:|---:|---:|
| Overall score, higher is better | 56.5 | **57.5** | 36.1 |
| Grouped Peak, μs | 564.87 | **459.26** | 1125.88 |
| LRU, μs | 877.08 | **349.92** | 805.50 |
| Development cycle, ms | 134.29 | **117.88** | 864.06 |
| Startup, μs | 170 | 174 | **73** |
| Geometric mean of 20 task medians, μs | 562.47 | 459.25 | 1122.42 |
| Tasks below 1000 μs | 14 | 17 | 8 |
| Source tokens | 6308 | 8022 | 10033 |
| Change tokens | 434 | 523 | 479 |

The [upstream log](replay.log) covers builds, changes, invalid input, three rounds and all 480 answers. The [raw measurements](replay.json) contain nine runs without absences or errors. The second half of the [recalculation](report.log) covers this match. Use source tokens to distinguish the two entries labeled Goodboy. Grouped Peak takes each four-task group's geometric mean per round, then its median across rounds, and combines the five medians with upstream rounding and log conventions. Task wins compare three-round medians.

| Round | 0.4.2 Peak, μs | 0.4.2 LRU, μs | TAS 7 LRU, μs | 0.4.2 overall | 0.3 overall |
|---|---:|---:|---:|---:|---:|
| 1 | 460.41 | 362.50 | 805.50 | 57.2 | 56.4 |
| 2 | 455.23 | 349.92 | 813.58 | 57.6 | 56.5 |
| 3 | 460.05 | 339.92 | 775.00 | 58.1 | 57.2 |

- Against 0.3, 0.4.2 reduced Peak time by 18.7% and development time by 12.2%. It won 13 tasks and lost mix, nbody, words, parse, vm, markdown and squeeze. Startup took slightly longer and both token counts increased.
- Against TAS 7 the grouped speedup was 2.452×, with 56.6% less LRU time. It won 19 of 20 tasks. Nbody took 700.40 μs versus 670.92 μs. Mix, shapes and vm still exceeded 1,000 μs.
- Arithmetic calibration took 146, 154 and 169 ms. The host was much quieter than in the initial run below. The two 0.4.2 executables were [byte-identical](machine.log), so code changes cannot explain the difference between sessions.

## Initial high-load run with a locally unpacked toolchain

| Metric | Goodboy 0.3.0 | Goodboy 0.4.2 | TAS 7.114.514 |
|---|---:|---:|---:|
| Overall score, higher is better | 57.5 | **58.3** | 34.2 |
| Grouped Peak, μs | 3001.69 | **2662.29** | 6674.24 |
| LRU, μs | 4341.02 | **2823.44** | 3598.17 |
| Development cycle, ms | 381.89 | **269.55** | 2800.29 |
| Startup, μs | 654 | 881 | **489** |
| Geometric mean of 20 task medians, μs | 3073.05 | 2714.29 | 6407.66 |
| Tasks below 1000 μs | 4 | 3 | 0 |
| Source tokens | 6308 | 8022 | 10033 |
| Change tokens | 434 | 523 | 479 |

The [initial log](contest.log) and [measurements](contest.json) cover nine runs, task times before grouping, 480 expected answers and machine calibration. The first half of the [independent calculation](report.log) agrees with the upstream ranking.

- Against 0.3, Peak time fell 11.3% and development time fell 29.4%. Against TAS, LRU took 21.5% less time and grouped speedup was 2.507×. Goodboy won 17 of 20 tasks and lost mix, nbody and markdown.
- Overall scores for 0.4.2 versus 0.3 were 55.6 versus 59.1, 60.8 versus 55.9 and 59.3 versus 55.1. LRU also lost to TAS in round one and won rounds two and three. All three 0.4.2 Peak times were retained, at 4734, 1824 and 2662 μs.
- The host was busy, sometimes with low-priority local tests. Calibration ranged from 411 to 1181 ms, nearly a factor of three. Three rounds can screen ideas but cannot establish a stable lead. The earlier 0.4.1 result of 1597 μs came from a different session in which 0.3 took 1806 μs. Absolute times across these sessions are incomparable.
- In this session alone, reaching 1000 μs would still require a 62.4% reduction.

## Language and offline discovery

The research distribution includes a [language prototype](intent.md) and [standalone synthesizer](offline.md) that can discover, compile and check a class of new programs offline. [Streaming rank](live.md) investigates the benefits and limits of reusing partial work. These experiments did not enter the matches.

The [future observations prototype](future.md) treats permission to append, undo and observe as part of program semantics. It synthesizes state, searches for shortest distinguishing operations and checks whether a past summary has lost information needed under new rules.

## Experiments and counterexamples

| Topic | What distinguishes the alternatives |
|---|---|
| [LRU](lru.md) | Read the requested node alongside the possible eviction victim. Test mixed operations, expiry, capacity two, clock wraparound and two random streams. |
| [Compiler](native.md) | Separate reusable link layout from the integer pool. Compare warm and clean builds byte for byte. Code and installation path changes trigger relinking. |
| [Frontend](lang.md) | Compare generated C and diagnostic text. Test comments, whitespace and source and token limits. |
| [Numbers and objects](num.md) | Compare a periodic bitmap sieve, mutually exclusive object updates and a rejected orbital simulation. |
| [Text](text.md) | Generalize tokenization into a Scanner. Compare JSON byte escaping and discard an inconsistent Markdown optimization. |
| [Snapshots, short keys and regular expressions](choices.md) | Represent versions by insertion time and use prefixes to find subtrees. Compare three short-key strategies and merge transitions using equivalent character classes. |

Two follow-up studies **were excluded from 0.4.2 and all scores above**. [Magellan](magellan.md) derives periodic ranking from round-robin orders and compares policies and kernels with matched evaluation budgets. [Sorting synthesis from counterexamples](discovery.md) records a separate experiment and its independent checks.

## Reproduction environment

Debian trixie ARM64 VM on Apple M4, two virtual CPUs and 1 GiB RAM. The [upstream baseline](https://github.com/CompilerBench/leaderboards/tree/af68be65dc8c6c26fb24a72fa58728bf2f89d241) changed only to register .boy comments and add entrants in an isolated directory. Timing, answers and scoring stayed intact. The compiler version and a binary comparison with the historical application identified [Goodboy 0.3](https://github.com/catoncat/goodboy/tree/325b281cab5050e1462957d8e2158fa9d59aa315). TAS used this [public entry](https://github.com/CompilerBench/leaderboards/tree/ff841871e12fa192eddb02b0c8eaf43127feda46) with its toolchain digest checked against its Dockerfile. Comparisons apply to these revisions.

Both runs supplied compilers with `--tool`. The low-load replay verified the [entry Dockerfile](https://github.com/catoncat/goodboy/blob/07f006a5ec3f178271ab9cd0db7403ac6302aa25/fighters/goodboy/Dockerfile) against [pinned public sources](https://github.com/catoncat/goodboy/tree/179ef03e17e70630ed9afbb670ba9201f5c1c97a) and used the default XZ-packed optimizer. All 61 file and command fingerprints matched [8a05f40](https://github.com/catoncat/leaderboards/commit/8a05f404e2579c0b242c0b9ed7eda7f2a3a95f33). The initial local build kept the optimizer unpacked with `GOODBOY_PACK=0`. Its Dockerfile still pointed to the preceding commit, the sole difference in Goodboy entry fingerprints.

[Public build checks](public-verify.log) compared compilers, development runtimes and complete release binaries. [Machine records](machine.log) give both the public `/publicapp` and local `/final` the SHA-256 `0960da6f7e9c95820082aef05698971ef973671514bef82b10c457a02b9be6e2`. Installed files totaled 13,700,858 bytes and the executable 132,768 bytes. Neither measures a Docker filesystem diff.

A separate [single round](exact.json) between sessions with the public defaults passed [480 answers](exact.log) at Peak 2824.90 μs. Neither three-way result includes it.

## Independent diagnostics

- **Low-load Linux binaries.** [Three rounds](quiet.json) alternated all three release binaries with at least one second per task per round and all 24 inputs. [Grouped results](quiet.log) for 0.3, 0.4.2 and TAS 7 were 566.47, 451.33 and 1128.72 μs Peak, with LRU at 877.96, 337.58 and 781.46 μs. The last line of the [raw log](quiet-raw.log) takes a geometric mean of individual task medians in a different order. This binary-only test produces no overall score.
- **Development cycle.** [Nine interleaved rounds](loops.json) reset workspaces and rotated compiler order. Only untimed edits ran in parallel. All 11 builds and checks ran serially. [Median total wall times](loops.log) for 0.3, 0.4.1 and 0.4.2 were 336.94, 378.85 and 296.45 ms. Version 0.4.2 won 8/9 rounds against each, with paired speedups of 1.133× and 1.191×. Its first build and check took a median 42.93 ms versus 24.97 ms for 0.3. Subsequent medians fell from 27.91 to 21.32 ms.
- **macOS binaries.** [Three runs](macpeak.json) and [grouped results](macpeak.log) put Peak for 0.3 and 0.4.2 at 3058.57 and 2370.94 μs, with LRU at 2611 and 1906 μs. TAS was absent. Linux absolute times are not comparable.

## Interleaved tests and unseen inputs

[Ten short rounds](hot.json) alternated 0.4.1, 0.4.2 and TAS 7. Every process saw all 24 inputs in a window of at least 35 ms. Times are task medians. Wins and ratios use contemporaneous pairs for 0.4.2 and TAS. Dividing aggregate medians would give a different statistic. See [all ten tasks](holdout.log).

| Task | 0.4.1, μs | 0.4.2, μs | TAS 7, μs | Paired speedup | Wins over TAS |
|---|---:|---:|---:|---:|---:|
| lru | 1969.10 | 1315.23 | 2066.43 | 1.563× | 10/10 |
| snapshots | 3558.60 | 1839.86 | 8008.84 | 4.596× | 10/10 |
| sieve | 3208.07 | 1239.02 | 8999.22 | 6.302× | 10/10 |
| mix | 8939.31 | 8852.01 | 8490.12 | 0.956× | 4/10 |

[Binary digests](fresh-cases.json) determined new random inputs. Each task used two sizes with four requests each, three independent launches in rotating order and at least 70 ms per launch. See [raw times](fresh.json) and [log](fresh.log). Both Goodboy builds passed all 160 requests. TAS 7 passed 159. On disagreement the harness deliberately exited nonzero and excluded the group from wins. Goodboy won 37 of the other 39 groups with a geometric mean paired speedup of 1.946×. LRU reached 1.538× and 2.259× at small and large sizes. Small mix reached 0.999× and large Markdown 0.904×.

[Replay](snapshot-check.log) isolated `snapshots 389580926 4733`. The [independent persistent tree](../../tools/holdout42.py) found that query 3580 looked up 0 in version 914, visiting node 135 last. The correct accumulator was `4b87d2f9`. Treating 0 as an unqueried sentinel ends that lookup early and gives `481ad2a0`, matching the [TAS revision](https://github.com/CompilerBench/leaderboards/blob/ff841871e12fa192eddb02b0c8eaf43127feda46/fighters/tas/jobs/snapshots.tas). Two one-node requests reproduced it. These extra inputs cannot change any official outcome.

## Verification and reproduction

- [Local verification](mac-test.log) covered 480 timed inputs, 24 changed answers, 402 additional ordinary requests, 131 additional changed requests, bad expectations, type errors and out-of-bounds reads. [Independent collection tests](data.log) covered 248 ordinary and 51 changed requests per build mode.
- The ASan and UBSan task tests (local archive, `sanitize.log`), [language and runtime tests](checked-sanitize.log) and [clean source kit tests](kit-test.log) passed.
- Of 106 upstream unit tests (local archive, `upstream.log`), 97 passed. Four needed official results and five a built website, so nine were skipped. The [CI check](ci.log) and [review](review.log) passed. A clean checkout lacks official results and standalone `arena.py verify` skips. All three matches used upstream `numbers.verify` through `arena.py fight` before writing the results.
- The two [public release assets](release.log) matched their local builds byte for byte. The research archive (local archive, `../../dist/goodboy-0.4.2-research.tar.gz`) contains tasks and local reproduction materials. The standalone toolchain source kit excludes entries, reference answers and compiler caches.

Recalculate saved results from the research archive root without retiming. The first command checks rules, answers, code counts and entry fingerprints and prints the high-load session, separate run and low-load replay in order.

```sh
python3 -B tools/v42_report.py
python3 -B tools/holdout42.py
python3 -B tools/v4_pairs.py --read evidence/v42/hot.json
python3 -B tools/loops41.py --read evidence/v42/loops.json
python3 -B tools/peak42.py evidence/v42/quiet.json
python3 -B tools/peak42.py evidence/v42/macpeak.json
```

For new measurements follow the [0.3 procedure](../v3/README.md) to create an isolated upstream checkout `ARENA`. Put the two versions in `fighters/goodbase` and `fighters/goodboy` and install the recorded TAS revision. Set `GB03` and `TAS7` to absolute compiler paths and `SRC042` to the extracted public sources verified against the Dockerfile. Run from the archive root with fresh temporary output paths.

```sh
LAB=$(mktemp -d)
(cd "$SRC042" && GOODBOY_PACK=1 sh tools/kit-linux.sh "$LAB/kit")
GB042="$LAB/kit/goodboy"
(cd "$ARENA" && python3 -B arena.py fight goodbase goodboy tas \
    --rounds 3 --all-must-show --tool "goodbase-native:goodboy=$GB03" \
    --tool "goodboy-native:goodboy=$GB042" --tool "tas-tas:tas=$TAS7" \
    --out "$LAB/new-match.json")
```

Use the same entrants and answers to check the Linux binaries separately. Compile the upstream timer, interleave all three programs and recalculate grouped scores.

```sh
cc -O2 "$ARENA/engine/clock.c" -o "$LAB/clock"
(cd "$ARENA/fighters/goodbase" && "$GB03" release "$LAB/v03" jobs/*.boy)
(cd "$ARENA/fighters/goodboy" && "$GB042" release "$LAB/publicapp" jobs/*.boy)
(cd "$ARENA/fighters/tas" && "$TAS7" build --no-pe main.tas -o "$LAB/tas7")
python3 -B tools/duel.py "$LAB/clock" "$LAB/new-match.json" \
    "$LAB/v03" "$LAB/publicapp" "$LAB/tas7" --seconds 1 --rounds 3 --out "$LAB/quiet.json"
python3 -B tools/peak42.py "$LAB/quiet.json"
```

To rerun the development cycle, also install 0.4.1 in `fighters/goodprev` in the isolated checkout and point `GB041` to its compiler.

```sh
python3 -B tools/loops41.py --upstream "$ARENA" \
    --kits "goodbase=$GB03" "goodprev=$GB041" "goodboy=$GB042" --out "$LAB/loops.json"
```
