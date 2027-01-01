<img src="logo.svg" width="112" alt="Goodboy, a floppy-eared pup">

# Goodboy

Goodboy is a small, statically checked programming language with a native toolchain. Write a command-line program with `fn main()`, or define jobs for a long-lived request process. A single command compiles all the source files into one executable.

This **0.4.2** kit uses one parser, type checker and optimizer for all programs. The compiler lowers checked operations to C11. See the [Chinese language reference](LANGUAGE.md) for details.

## First program

A POSIX shell, Make and a C11 compiler such as Clang or GCC are enough to build the host kit. Tests also use Python 3.11 or later. From the unpacked directory, run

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
