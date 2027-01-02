# Goodboy research and reproduction guide

The [language reference](LANGUAGE.md) describes the current language. This guide connects research questions to implementations, controls and measurements. The [archive guide](evidence/README.md) explains how to check the original inputs. For the ideas behind these experiments, see [What can a compiler discover?](DISCOVERY.md).

| Start here | What you can reproduce |
| --- | --- |
| [Compiler examples](#programs-to-try) | Derive state, plan under uncertainty and revise a candidate after a counterexample. |
| [Synthesis prototypes](#offline-algorithm-synthesis) | Compare histories and generate programs from event rules. |
| [Learning and transfer](#learning-and-transfer) | Compare a learner with and without prior experience. |
| [Instrument identification](#the-24th-measurement) | Distinguish a correct guess from a conclusion forced by observations. |
| [Compiler performance](#optimization-studies) | Compare alternative implementations on the same inputs. |
| [Build and test](#offline-smoke-tests) | Exercise the compiler and runtime in a development checkout. |
| [Historical benchmarks](#reproducing-early-competition-runs) | Reproduce the benchmark setup with a separate upstream checkout. |

Run commands from the repository root. The development checkout includes tools and data omitted from the portable source kit. To build both the kit and a research archive under `dist/`, run `make research`. Historical binaries, release logs and CI downloads may require separate copies. All timings and version numbers belong to the individual studies.

## Programs to try

```sh
make -s -j2 kit
build/goodboy check --explain examples/parcels.boy
printf '132?-?1\n' | build/goodboy run examples/parcels.boy
```

### Planning after a correction to the record

The [print shop](examples/printshop.boy) specifies a paper-jam log, maintenance rules, press times and a delivery goal. The author defines how to compute the longest run of jams from scratch. Goodboy derives both how to maintain that value after an edit and when to ask for the paper width.

```sh
make -s -j1 kit
d=$(mktemp -d)
build/goodboy controller "$d/shop" examples/printshop.boy
"$d/shop"
printf 'wide\n' | "$d/shop" 2
"$d/shop" 2 4 || test "$?" -eq 3
```

The first invocation uses the universal press. Correcting the third entry to record a jam makes the controller ask for the roll width and select the matching press. After the fifth entry also becomes a jam, the controller can no longer guarantee delivery on time and exits with status 3. All three runs use the same executable. See [editing history](design/EDITS.md), [generating a controller from a goal](design/ACTION.md) and the [independent checks and costs](evidence/dual43/README.md).

### Learning how to search

Run `sh tests/practice43/demo.sh` to train on two sets of exercises and correct the wiring of four electronic display labels. In this example, the larger course reduces node expansions from 3,123 to 1,226. Both solutions guarantee at most four observations. Other problems can regress. The planner uses experience only when you pass `--memory`. See the [walkthrough](design/PRACTICE.md) and [three rounds of evaluation and counterexamples](evidence/practice43/README.md).

### Challenging a learned policy

Run `sh tests/refine43/demo.sh` to infer when actions can be removed from a rule table. The experiment tests two generations of search policies on pickup and delivery problems and feeds the counterexamples into the next round. Across three rounds of new problems, simply repeating the selected old exercises sometimes cost less. This experiment runs separately from the default toolchain. See the [usage guide](design/REFINE.md) and [results and controls](evidence/refine43/README.md).

### Revising compiler hypotheses

The [packing example](examples/cartons.boy) defines capacity and the minimum box count. The [settlement example](examples/settlement.boy) specifies business dates. The [order example](examples/event_charges.boy) defines charges over the full history. Counterexamples can lead the compiler to replace a formula, reorder queries or rebuild the state it keeps. A separate checker validates each replacement independently of the proposal generator. The [two held-out evaluations](evidence/find43/README.md) report limits, compilation costs and regressions.

```sh
make -s -j1 kit
build/goodboy run --explain examples/settlement.boy -- 10 2
build/goodboy run --explain examples/cartons.boy
printf '023-13\n' | build/goodboy run --explain examples/event_charges.boy
```

The source distribution produced by `make bundle` builds and runs without Python. To check the proposal generator, original counterexamples and per-task results, run `make -s -j1 find-study` in the development checkout.

### Can an edit change the town in one second?

```sh
make -s -j1 kit
printf 'grace\n+\n' | sh tools/town.sh
```

The [town experiment](evidence/town43/README.md) starts with three households owing ten credits each and changes the rules for existing debt at settlement. The test compares two policy changes, each expressed as a function and as a minimum-value constraint. A separate run tests a decision to donate to a shelter. The experiment replays each patch, two histories that appear identical at settlement and the downstream effects.

All four patches passed on the first attempt. None took effect within a second of receiving the request. The earliest visible change took 12.42 seconds. Once the patch was available, median times for compiling, restarting, replaying the history and producing a new bill ranged from 308 to 355 ms.

## Offline algorithm synthesis

The [future-observation experiment](evidence/v42/future.md) derives the state to keep from allowed operations and observable results. It can find a shortest continuation that distinguishes two histories. The [offline synthesizer](evidence/v42/offline.md) takes an ordinary two-argument Goodboy cost function. The [intent language prototype](evidence/v42/intent.md) also expresses event types, ordering and output timing so the compiler can exclude illegal algorithms. These research tools emit standalone `.boy` source files without calling a model. Use a fresh output directory for each build.

```sh
make -s kit
tools/goodboy-intent build tests/invoice.intent build/invoice-example
printf '%s\n' '[{"revision":0,"country":0,"tier":1},{"revision":1,"country":0,"tier":2}]' | tools/goodboy-intent run build/invoice-example
```

The two records should produce a charge of 88. The output directory contains the selected source in `program.boy` and the checks and candidate timings in `proof.json`. The [experiment report](evidence/v42/intent.md) describes the input and semantic limits. This prototype runs separately from the compiler.

## Deriving the state to retain

The [offline discovery tool](evidence/memory/README.md) derives state variables and update formulas from distinctions that future observations can reveal. Given this ordered-pair specification, it derives one auxiliary accumulator. The run should return 16.

```sh
make -s kit
tools/goodboy-solve tests/parcels.future build/parcel-example
printf '%s\n' '[{"weight":1},{"weight":3},{"weight":2}]' | tools/goodboy-future run build/parcel-example
```

The tool can also run [trusted Python specifications](evidence/memory/cli.md). These execute on your machine. To check the certificates and source for six generated programs without repeating the search, run `sh tools/remember/archive.sh` from a full clone. The [replay procedure](evidence/memory/README.md#reproduction) explains how the protocol hashes enter the random seeds. This experiment requires the research distribution.

## Learning and transfer

The [study and reproduction instructions](evidence/learn43/README.md) compare performance on each task before and after training, with active practice, random practice and removal of learned experience. The experimental `study`, `reflect` and `infer` commands run locally. They handle bounded integer problems and can still give incorrect answers. The default compiler leaves these policies disabled.

## The 24th measurement

The [unfamiliar-worlds study](evidence/outer43/README.md) explores how to construct a scale and inverse operations when button meanings are unknown. The [generational study](evidence/culture43/README.md) compares passing on programs, observing fragments of actual behavior and starting from scratch. The [uniqueness study](evidence/cert43/README.md) asks which correct answers follow uniquely from the available evidence.

The [instrument example](examples/instrument.boy) chooses a setting of eight switches for each of at most 24 measurements. If readings are deterministic, noise-free and depend on at most four switches, the program can determine whether the observed readings uniquely identify the entire function. This command replays an independent author’s instrument 7. A device that replies one line at a time can supply the input instead.

```sh
make -s -j1 kit
build/goodboy release build/instrument examples/instrument.boy
printf '%s\n' '?' 2 2 1 2 1 1 2 1 3 0 3 3 0 0 3 0 0 2 3 1 1 0 2 3 | build/instrument
```

The last query is 164 and the final line is `= 165 2233001100112233`. See the [instrument protocols](examples/INSTRUMENTS.md) for the two output formats and their guarantees.

## Inferring how many switches matter

The [open-ended identification example](examples/INSTRUMENTS.md#without-a-dependency-bound) allows any number of relevant switches from zero to eight. It proposes rules, actively seeks settings where the rules disagree and identifies an untested condition at each step. Predictions for the full table at measurements 24, 48 and 96 remain provisional. The `verify` option takes 160 additional readings to check the entire table.

```sh
make -s -j1 kit
build/goodboy release build/inquire examples/inquire.boy
build/inquire < evidence/open43/analysis/replies.txt
build/inquire verify < evidence/open43/analysis/miss-replies.txt
```

The first instrument refuted the earlier prediction at measurement 49. On the second, the same incorrect prediction survived for 60 steps. The sole exception appeared at measurement 234. See the [blind tests, individual rule checks and replay](evidence/open43/README.md).

## Offline smoke tests

Use a local C11 compiler, Make, a POSIX shell and Python 3.11 or later. The macOS runs used the system Clang. The following commands run offline from a full development checkout.

```sh
make -j2 example
build/goodboy check examples/ledger.boy examples/ledger_lib.boy
build/goodboy run examples/summary.boy -- 2 4 4 4 5 5 7 9
make typed-jobs
build/goodboy run examples/ledger.boy examples/ledger_lib.boy -- tea 149 3
printf '2 + 3 * (9 - 4)\n' | build/goodboy run examples/calc.boy
build/goodboy run examples/standings.boy -- Moe 9 Rae 17 Cal 9
printf 'median 19 200 21\n' | build/goodboy run examples/median.boy
printf 'records 0 10 3\n' | build/goodboy run examples/records.boy
printf 'records 0 10 3\n' | build/records
make -j2 test NUMBERS=evidence/v3/v7.json
make bundle
printf 'sort 2774813107 100\nlife 2774813107 16 4\n' | build/arena
```

[median.boy](examples/median.boy) returns `00000015`, the hexadecimal representation of 21. The standalone [records.boy](examples/records.boy) example returns `00000004`. The final two queries return `47f83380` and `79c50e86`. The competition entry has 24 entry points and eight modified implementations. The tests include three expected values per task, deliberately ill-typed programs and bounds violations.

## Optimization studies

The [0.4.2 report](evidence/v42/README.md) collects measurements and reproduction steps. Earlier comparisons cover [0.4.1](evidence/v41/README.md), the frozen [0.4.0-dev research distribution](evidence/v4/README.md), [0.3 matches](evidence/v3/README.md) and the [0.1 baseline](evidence/RESULTS.md). The competition program runs the selected code directly. Its executable excludes the research search procedure, training data, official answers and timing harness.

| Study | Reproduction command | What to check |
|---|---|---|
| [Cache expiration](evidence/v42/lru.md) | `make -s build/test-lru42 && build/test-lru42` | Compare age order, return values and list links after every step. |
| [Incremental linking](evidence/v42/native.md) | `python3 -B tests/native42.py "$GOODBOY04"` | Compare against clean Linux builds byte for byte, including a change to 3,073 integers. |
| [Snapshot trees and byte processing](evidence/v42/choices.md) | `python3 -B tools/v4_pairs.py --read evidence/v42/pair.json` | Recompute the gain from two-byte transitions and review rejected candidates. |
| [Language and compiler](evidence/v4/emit.md) | `make checked-test` | Check recursion, argument evaluation order and the lifetimes of files and buffers. |
| [Math and arrays](evidence/v4/numbers.md) | `python3 -B tests/v4_numbers.py --upstream "$UPSTREAM"` | Vary the input size and check orbital trajectories bit for bit. |
| [Collections](evidence/v4/data.md) | `python3 -B tests/v4_data.py --arena "$UPSTREAM"` | Verify historical queries, short keys and queues. |
| [Text](evidence/v4/text.md) | `python3 -B tests/v4_text.py --arena "$UPSTREAM"` | Exercise parsers, the virtual machine and text processing on new inputs. |
| [General library](evidence/v4/library.md) | `python3 -B tests/v4_library.py --arena "$UPSTREAM"` | Check codecs, dates, files and large integers. |
| [Bounded keys and four-way recurrences](evidence/proven3.md) | `make checked-test` | Prove the recurrence symbolically and check each key, the ordering, the final state and side effects. |
| [Floating-point multiplication](evidence/matrix3.md) | `python3 -B tools/matrix3.py` | Fuse multiply-add operations only when exactness is proved. Keep the original path for high-precision inputs. |
| [Interpreter](evidence/v41/vm.md) | `python3 -B tests/vm3.py --sanitize` | Split blocks at jump targets and fold consecutive pushes into their consumers. |
| [Cache lookup](evidence/cache3.md) | `python3 -B tools/cache3.py --study` | Combine lookup and fill, then compare hit rates and expiration policies. |
| [Orbital simulation](evidence/orbit3.md) | `python3 -B tools/orbit3.py --help` | Compare 36 state values bit for bit and measure both GCC and Clang builds. |
| [Stable sorting](evidence/order-learning.md) | `python3 tools/learn_order.py --replay evidence/order-m4.csv` | Refit a shallow decision tree from measured costs. |
| [Count-table locality](evidence/locality-final.md) | See the commands at the end of the linked report. | Compare algorithm choices for the same keys presented in different orders. |
| [Counting during key generation](evidence/RESULTS.md#counting-during-key-generation) | `make rank-study` | Check the complete permutation, stability among equal keys and the general sorting fallback introduced in the 0.2 work. |
| [Matrix multiplication](evidence/mm-search.md) | `python3 tools/mm_search.py` | Enumerate 48 register layouts on ARM64 while holding the target shape out of training. |
| [Object methods](evidence/shape-search.md) | `python3 tools/search_shapes.py --out build/shapes-experiment` | Synthesize equivalent arithmetic expressions and compare two storage widths in a standalone experiment. |
| [Input order](evidence/policy-m4.csv) | `make probe` | Compare sorted and shuffled inputs across different key ranges. |
| [Sorting and reduction](evidence/fusion-m4.csv) | `make fusion` | The direct-reduction control omitted the full permutation, so the competition entry excluded it. |

The historical scripts for the 0.3 series assume that version’s source layout. Use the corresponding research distribution. To retrain the ordering policy on another machine, run `python3 tools/learn_order.py --csv build/order.csv`. Only `--install` replaces the rule in the source tree. Validate any gains on independent applications before drawing conclusions from synthetic data.

## Linux ARM64 toolchain

Use Debian trixie on ARM64 with GCC, binutils, `libc6-dev`, `musl-tools`, `musl-dev`, `tcc`, `libtcc-dev`, `xz-utils` and `xzdec`. Run these commands from the repository root and choose a destination directory that does not yet exist. Release binaries require the ARMv8 cryptography extensions.

```sh
sh tools/kit-linux.sh "$PWD/build/linux-kit"
export PATH="$PWD/build/linux-kit:$PATH"
goodboy build build/dev fighters/goodboy/jobs/*.boy
build/dev --test fighters/goodboy/tests/*.boy
goodboy release build/release fighters/goodboy/jobs/*.boy
```

Each development build checks the entire source. After the first link on Linux ARM64, libtcc saves the layout in `OUTPUT.gbo`, omitting the contents of the integer pool. If the generated code, pool size, installation path and toolchain identity all match, the compiler writes a complete executable with the current constants. Use a trusted build directory, keep the compiler’s companion file names intact and use separate outputs for concurrent builds. Development binaries depend on the toolchain’s installation path.

Release builds use GCC, the assembler and static musl to produce standalone executables. By default, the installer packs the optimizer with XZ. Each release build unpacks it into the output directory and removes it on exit, requiring about 45 MiB of temporary space. Installing with `GOODBOY_PACK=0` avoids unpacking at the cost of more permanent disk space. Both modes precompile only the standard library.

Running `docker build --platform linux/arm64 --target native-dev fighters/goodboy` from the repository root downloads and verifies the pinned 0.4.2 source before building the toolchain image. The recorded measurements used a Debian virtual machine under Apple’s `container` tool, with no Docker daemon running.

## Reproducing early competition runs

Some early records use the name Racce. The [original sketch](design/racce.svg) and [preview](design/racce.png) date from that period.

Use a trusted local checkout of [CompilerBench at af68be6](https://github.com/CompilerBench/leaderboards/tree/af68be65dc8c6c26fb24a72fa58728bf2f89d241). Set `UPSTREAM` to that directory and `NUMBERS` to the local copy of the [official numbers.json](https://compilerbench.github.io/leaderboards/data/numbers.json).

```sh
make -j2 test NUMBERS="$NUMBERS"
python3 tools/holdout.py "$UPSTREAM"
make sanitize UPSTREAM="$UPSTREAM"
python3 tools/compare.py evidence/arm-fight.json evidence/optimized.json
python3 tools/calibrate.py evidence/optimized.json evidence/disk-optimized.txt
python3 -B tools/next_tas.py
# tools/upgrade_report.py requires historical release logs omitted from this checkout.
python3 -B tools/v3_report.py
python3 -B tools/v41_report.py
python3 -B tools/v42_report.py
```

Set `GOODBOY04` to the absolute path of a locally installed 0.4.2 executable. Put Goodboy and the [competition version of TAS](https://github.com/CompilerBench/leaderboards/blob/af68be65dc8c6c26fb24a72fa58728bf2f89d241/fighters/tas/Dockerfile) on `PATH`. The first token count downloads the official tokenizer data.

`tools/stage.py` copies the trusted upstream checkout into a new directory, registers the comment syntax for `.boy` files and copies the local competition entry unchanged. Run `arena.py ci` there to generate the workflow. The original checkout remains intact and these commands make no external submission.

```sh
python3 tools/stage.py "$UPSTREAM" build/rehearsal
cd build/rehearsal
python3 arena.py ci
python3 arena.py ci --check
python3 arena.py review goodboy
PYTHON_CPU_COUNT=2 python3 arena.py fight tas goodboy --rounds 3 --all-must-show --tool goodboy-native:goodboy="$GOODBOY04" --out ../new.json
```

Under the [competition procedure at the time](https://github.com/CompilerBench/leaderboards/blob/main/CONTRIBUTING.md#9-open-the-pull-request), the pull request ran one correctness round. Official scoring used 15 rounds after merge. Local simulations guided optimization decisions.
