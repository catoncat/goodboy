<img src="logo.svg" width="112" alt="Goodboy, a floppy-eared pup">

# Goodboy

Goodboy is a small, statically checked programming language with a native toolchain. Write a command-line program with `fn main()`, or define jobs for a long-lived request process. A single command compiles all the source files into one executable.

**0.4.3-dev** is a prerelease. The compiler can infer an implementation from a bounded specification and turn supported batch computations into incremental updates. It checks the program and lowers it to C11. Building and running an application requires a POSIX shell, Make and a C11 compiler with 128-bit integer support. It works offline without Python or a model. See the [Chinese language reference](LANGUAGE.md) for semantics and limits.

## Correct the past and choose the next action

The [print shop](examples/printshop.boy) defines the downtime calculation, the presses, the available observation and a delivery goal. The compiler derives updates for corrected records. A planner written in Goodboy chooses actions under uncertainty.

```sh
make -s -j1 kit
d=$(mktemp -d)
build/goodboy controller "$d/shop" examples/printshop.boy
"$d/shop"
printf 'wide\n' | "$d/shop" 2
"$d/shop" 2 4 || test "$?" -eq 3
```

The same binary chooses a universal press, asks for the roll width, or reports that it cannot guarantee delivery. To bind inputs early and inspect a standalone policy, run `build/goodboy plan "$d/policy.boy" examples/printshop.boy -- 2`. See [editable history](design/EDITS.md) and [planning](design/ACTION.md). Run `make -s -j1 dual-test` with Python 3 installed for the independent test oracles.

Run `sh tests/practice43/demo.sh` to learn from earlier planning tasks and apply two successive memories to a new display calibration problem. Use `make -s -j1 practice-test` for offline checks. Both commands work without Python. [Search experience](design/PRACTICE.md) describes the optional `practice`, `remember` and `--memory` interfaces and their limits.

## Discover an implementation

How many boxes does an order need? In [cartons.boy](examples/cartons.boy), the author gives the capacity and asks for the smallest feasible count.

```text
discover fn cartons(units: u32) -> u32 over (257u) {
    first boxes in 23u { boxes * 12u >= units }
}
```

The compiler first guesses one box per unit. Two units disprove that guess. It infers `(units + 11u) / 12u` and checks every input from 0 through 256. Calls outside that range use the original specification. The [settlement example](examples/settlement.boy) changes the search order after a failed split. The [event example](examples/event_charges.boy) derives incremental updates from nested loops.

```sh
make -s -j1 kit
build/goodboy run --explain examples/cartons.boy
build/goodboy run --explain examples/settlement.boy -- 10 2
printf '023-13\n' | build/goodboy run --explain examples/event_charges.boy
sh tests/native43/discovery.sh
```

Use `--discovery=source` to compare against sequential evaluation. A verified plan can still be slower on your input distribution. See [the language reference](LANGUAGE.md) for the supported pure fragment and resource limits.

## Change the town rules

The [bakery simulation](examples/town.boy) keeps a journal for three households. Run `sh tools/town.sh` after building the kit. Choose `old`, `grace`, `scale` or a trusted local Goodboy policy path at closing. After the new law takes effect, choose `+` to donate a loaf to the shelter or `-` to decline. The shell restarts the program and replays the journal at each boundary. These decisions can come from a person or an external controller. No model is bundled.

```sh
printf 'grace\n+\n' | sh tools/town.sh
```

## First program

The full test suite also uses Python 3.11 or later. From the unpacked directory, run

```sh
make -j2
export PATH="$PWD/build:$PATH"
printf '2 + 3 * (9 - 4)\n1 / 0\n2 + 2\n' | goodboy run examples/calc.boy
goodboy check examples/ledger.boy examples/ledger_lib.boy
goodboy run examples/summary.boy -- 2 4 4 4 5 5 7 9
goodboy release build/ledger examples/ledger.boy examples/ledger_lib.boy
build/ledger 'green tea' 125 3 cake 405 2
make -j2 test
```

The [calculator](examples/calc.boy) implements a recursive expression parser. It prints `17`, reports an error at byte 2, and continues with `4`. The [ledger](examples/ledger.boy) reads name, cents and quantity triples. This order totals 11.85. Try [counting words](examples/tally.boy), [ranking scores with stable ties](examples/standings.boy), or [converting digits from another base](examples/numeral.boy).

The [statistics example](examples/summary.boy) prints `mean 5, stddev 2`. It computes both values in one pass. Try changing one input or adding another. A method call like `s.observe(x)` passes `s` as the first argument to `observe`. An append-only `Buffer` exposes immutable byte strings via `contents()`. A later append preserves earlier snapshots.

## Checked programs

```text
fn main() {
    while true {
        let line = read_line();
        if eof() { break; }
        print(show(len(line)) + " bytes");
    }
}
```

`goodboy check` resolves declarations across files, then checks the body of every function, even dead branches. This step needs no C compiler. `build` and `release` run the same checks before producing a native executable. Functions and records may appear in any order. A `main` program takes its arguments from `argc()` and `arg(i)`. Pass arguments to the build-and-run command after `--`.

```sh
goodboy run examples/standings.boy -- Moe 9 Rae 17 Cal 9
goodboy run examples/numeral.boy -- 2 110101
```

`let` fixes a binding and `var` allows reassignment. Types include `int` (signed 64 bits), `u32`, `f64`, `bool`, `str`, named records, library handles and `[T]` arrays. Use `1u` for an unsigned literal. Numeric conversions are explicit. Integer arithmetic wraps. Expressions evaluate left to right, with short-circuit logic. Strings are immutable byte sequences. All indexed accesses are checked, including accesses through copied array handles, record fields and function arguments. Records copy by value. Arrays share mutable storage, including through a `let` binding.

A checked job takes one to three u32 arguments and returns a u32. The two operations below are also available in regular functions.

```text
job sample(x: u32, n: u32) -> u32 {
    rank keys, ids by i in n {
        x = (x + 7u) * 15u - x - 2u;
        yield x >> 21u;
    }
    fold value from 11u by j in n times 37u {
        yield keys[ids[j]] + j;
    }
    return value;
}
```

`rank` produces every key and the full stable permutation. The compiler can recognize a pure affine state update through parentheses, constant arithmetic and reordered operands. It computes four consecutive states with independent recurrences. Extra effects force the general path. `fold` has the semantics of updating a hidden accumulator with `acc * factor + term` modulo 2^32. Each producer runs once per index in order, even when the arithmetic is split across four lanes. See [the optimizer](compiler/affine.h), [the runtime](runtime/proven_rank.h) and [end-to-end tests](tests/recurrences.py).

Allocations live in regions. Checked loops can reuse scratch space when temporary values cannot escape an iteration. The compiler retains storage conservatively in other cases. Long-running programs that retain data should plan their memory usage. There is no tracing garbage collector. Programs run on a single thread.

## Constructing byte strings

When the length is known, `bytes` takes a snapshot of the length and allocates the final string once. Each iteration yields a checked byte from 0 to 255. The result is immutable. This example reverses bytes in order, including embedded zeroes.

```text
fn reverse_bytes(s: str) -> str {
    bytes output by i in len(s) { yield s[len(s) - 1u - i]; }
    return output;
}
```

Run `printf 'Hello!\n' | goodboy run examples/upper.boy` for a complete [ASCII filter](examples/upper.boy).

## Running jobs

The [median example](examples/median.boy) selects the middle of three readings using stable ranking. Try it alongside the [record counter](examples/records.boy).

```sh
goodboy build build/demo examples/median.boy examples/records.boy
printf 'median 19 200 21\nrecords 0 10 3\n' | build/demo
build/demo --test examples/median.test examples/records.test
```

The demo prints `00000015` and `00000004` on separate lines. Each request is a job name and one to three unsigned decimal arguments. The runtime prints eight lowercase hex digits and flushes after every answer. End the stream with EOF. Keep each line within 511 bytes including the newline.

In a [test file](examples/records.test), append the expected result in decimal without leading zeros or in `0x` hexadecimal. A leading zero selects octal. The executable accepts multiple files after `--test` and exits with a nonzero status on the first failure. Each file must contain at least one case.

## Derive a function from a running program

Use a trusted program with a deterministic integer observation. This example infers the fourth observation of a bike dispatch application, compiles a new Goodboy file and checks all 3,249 input pairs in the square from −28 to 28. The last command prints 8 and 10. Inputs outside the checked square raise an error. See [the language reference](LANGUAGE.md) for the sampling and full-grid search limits.

```sh
make -s kit
D=$(mktemp -d)
build/goodboy derive "$D/legs.boy" 28 4 tests/native43/apps/first.boy
printf '%s\n' -5 3 6 -2 | build/goodboy run "$D/legs.boy"
```

## Build modes

`make` builds the host kit in `build/`. Keep its files together. The [driver](compiler/goodboy) uses the host C compiler selected by `CC` (default `cc`). `build` compiles the generated module at `-O0` and `release` uses `-O3`. Both link the precompiled standard library. `run` builds a temporary development executable and removes it on exit. `emit` prints the generated C before backend type checking.

An optional [Linux ARM64 kit](tools/kit-linux.sh) targets Debian trixie on AArch64 with the ARMv8 crypto extensions. Install the following build dependencies and choose a fresh destination. A packed kit needs about 45 MiB of temporary space during a release build.

```sh
apt-get install gcc libc6-dev binutils musl-tools musl-dev tcc libtcc-dev xz-utils xzdec tar
sh tools/kit-linux.sh "$PWD/build/arm-kit"
build/arm-kit/goodboy build build/dev examples/records.boy
build/dev --test examples/records.test
build/arm-kit/goodboy release build/static examples/records.boy
build/static --test examples/records.test
```

The [native driver](compiler/native.c) type-checks the full source on each development build and separates integer data from generated code. The driver saves a linked layout in `OUTPUT.gbo` and omits the integer pool contents. Programs without integer literals can also reuse a layout. When the generated code, pool size, installation path and toolchain identity match, the driver writes a complete executable with the current pool. Keep the installation fixed and use a trusted project directory. Reserve `OUTPUT.gbo` for the compiler. Use separate output names for concurrent builds. If you change a toolchain in place or suspect a damaged layout, remove the sidecar to force a fresh link. Release builds compile the full program independently.

The driver needs /proc and an installation path without commas, colons, double quotes, backslashes or line breaks. Development executables depend on the kit's musl loader and shared library at their installed paths. Release builds use GCC's C backend, GNU assembler and linker, and static musl. By default, each release build unpacks the XZ-compressed optimizer archive into a temporary directory beside the output and cleans it up on exit. Set `GOODBOY_PACK=0` when creating the kit to keep these tools unpacked.

The optional `study`, `reflect`, `questions` and `infer` commands work offline. They explore two-input integer programs in a small finite domain. Predictions fit the supplied observations and still require independent checking. See the last section of [LANGUAGE.md](LANGUAGE.md) for the input format and limits. The offline source-kit test exercises these commands from a clean build.

## A program that selects its own measurements

The [instrument example](examples/instrument.boy) chooses up to 24 settings for eight binary switches. A deterministic device returns one digit from 0 to 3 at a time. Provided at most four switches matter, the program can certify that a single function agrees with all the measurements. It can also report ambiguity (`= ?`) or a contradiction (`= !`). An unobserved fifth dependency can invalidate a conditional certificate.

```sh
make -s -j1 kit
build/goodboy release build/instrument examples/instrument.boy
printf '%s\n' '?' 2 2 1 2 1 1 2 1 3 0 3 3 0 0 3 0 0 2 3 1 1 0 2 3 | build/instrument
```

This transcript ends with setting 164 followed by `= 165 2233001100112233`. For a new device send `?` on its own line, then answer each setting as it appears. The sixteen digits give the output on ascending submasks of the reported mask.

## Learning without a limit on relevant switches

[The second example](examples/inquire.boy) allows any deterministic response on the same eight switches. Compile it with `build/goodboy release build/inquire examples/inquire.boy`. Run `build/inquire`, send `?` and reply to each numeric setting with one digit as above. At 24, 48 and 96 readings it reports a provisional table. The flag after `=` indicates whether the program would use the table (1) or reserve judgment (0). Both can be wrong. The table is indexed by settings 0 through 255.

`min` is the fewest switches any explanation consistent with the readings could use. `hide=m/p` gives an untested condition `(x & m) == p`. The program logs the first contradiction of the previous public table in `break`. Run `build/inquire verify` to check all remaining settings before accepting a result. Reports require no reply. A single dot ends the session for that device. See [LANGUAGE.md](LANGUAGE.md) for details.

## Decide from partial knowledge

A `decide` declaration lists the facts an action needs and the price of asking about unknown facts. The compiler generates a question policy. Try the [telescope](examples/observatory.boy) or [harbor bakery](design/QUAY.md).

```sh
make -s -j1 quay
sh tools/quay43/demo.sh
make -s -j1 decide-test quay-test
```

The demo runs offline. The two test targets also use Python 3.11 or newer. Open the [self-contained replay](evidence/quay43/harbor.html) locally to see the same morning through three different residents' eyes. Live consultation is optional and requires explicit invocation.
