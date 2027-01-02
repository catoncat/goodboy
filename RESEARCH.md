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

Use a local C11 compiler, Make, a POSIX shell and Python 3.11 or later. Run these commands from a full development checkout.

```sh
make kit
build/goodboy check examples/ledger.boy
build/goodboy run examples/median.boy -- 19 200 21
build/goodboy run examples/records.boy -- 0 10 3
make docs-test
sh tests/world/estuary/check.sh
```

The median program prints `21`. The walk sets four records. Both examples read their arguments in `main`. A file of functions without an entry point can be checked and imported independently.

## Optimization studies

The [ordering library](runtime/order.c) implements several ways of sorting keys while retaining the original positions. Run `make rank-study` for the language tests. Use `make test` to check evaluation order, bounds and resource lifetimes. To see how a change can affect people beyond the immediate participants, run `make world-test` and inspect the paired traces in [Estuary](tests/world/estuary/).

Archived experiments refer to the compilers and program versions used for the original measurements. See the [archive guide](evidence/README.md) for provenance and replay instructions.
