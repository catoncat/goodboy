<img src="logo.svg" width="112" alt="Goodboy, a floppy-eared pup">

# Goodboy

Goodboy is a small, statically checked programming language with a native toolchain. Write a command-line program with `fn main()`, or define jobs for a long-lived request process. A single command compiles all the source files into one executable.

This is the **0.3.0 release**. The checked language has a parser, type checker and optimizer in the compiler. It lowers to C11. Existing 0.2 jobs keep their original syntax and C type rules. The [Chinese language reference](LANGUAGE.md) covers both modes.

## First program

A POSIX shell, Make and a C11 compiler such as Clang or GCC are enough to build the host kit. Tests also use Python 3.11 or later. From the unpacked directory, run

```sh
make -j2
export PATH="$PWD/build:$PATH"
printf '2 + 3 * (9 - 4)\n1 / 0\n2 + 2\n' | goodboy run examples/calc.boy
goodboy check examples/ledger.boy examples/ledger_lib.boy
goodboy release build/ledger examples/ledger.boy examples/ledger_lib.boy
build/ledger 'green tea' 125 3 cake 405 2
make -j2 test
```

The [calculator](examples/calc.boy) implements a recursive expression parser. It prints `17`, reports an error at byte 2, and continues with `4`. The [ledger](examples/ledger.boy) reads name, cents and quantity triples. This order totals 11.85. Try [counting words](examples/tally.boy), [ranking scores with stable ties](examples/standings.boy), or [converting digits from another base](examples/numeral.boy).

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

`goodboy check` resolves declarations across files, then checks the body of every function, even dead branches. Checked files need no C compiler for this step. `build` and `release` run the same checks before producing a native executable. Functions and records may appear in any order. A `main` program takes its arguments from `argc()` and `arg(i)`. Pass arguments to the build-and-run command after `--`.

```sh
goodboy run examples/standings.boy -- Moe 9 Rae 17 Cal 9
goodboy run examples/numeral.boy -- 2 110101
```

`let` fixes a binding and `var` allows reassignment. The types are `int` (signed 64 bits), `u32`, `bool`, `str`, named records and `[T]` arrays. Use `1u` for an unsigned literal. Numeric conversions are explicit. Integer arithmetic wraps. Expressions evaluate left to right, with short-circuit logic. Strings are immutable byte sequences. All indexed accesses are checked, including accesses through copied array handles, record fields and function arguments. Records copy by value. Arrays share mutable storage, including through a `let` binding.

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

## C-compatible jobs

Save this as `triangles.boy`.

```c
job triangles(start, n) {
    vec U sums(n + 1ull);
    sums[0] = start;
    each i in n {
        sums[i + 1] = sums[i] + i + 1;
    }
    return sums[n];
}
```

```sh
goodboy emit triangles.boy
goodboy build build/demo triangles.boy
printf 'triangles 0 4\ntriangles 7 0\n' | build/demo
goodboy release build/records examples/records.boy
build/records --test examples/records.test
```

The demo prints `0000000a` and `00000007`. Each input line contains a job name and one to three unsigned decimal arguments. A job returns a single unsigned 32-bit number. The runtime prints eight lowercase hex digits and flushes after every answer. End the stream with EOF. Keep each line within 511 bytes including the newline.

In a [test file](examples/records.test), append the expected result in decimal or `0x` hexadecimal. The executable accepts multiple files after `--test` and exits with a nonzero status on the first failure. Each file must contain at least one case.

## Stable ranking

A `rank` statement produces two checked vectors. The first contains the generated keys in input order. The second holds the indices that would sort them. This example returns the index of the upper median, breaking ties by input order.

```c
job middle(seed, n) {
    rank key, order by i in (n) using ((U)(seed + 7*i) & 15);
    return n ? order[n/2] : 0;
}
```

For `middle 2 5`, the keys are 2, 9, 0, 7 and 14. The sorted indices are 2, 0, 3, 1 and 4, so the answer is `00000003`. The length is evaluated once. The key expression is evaluated once per index, in ascending order. Both length and keys are converted to `U`. Write `rank key, order reverse by i in (n) using (expression);` to reverse only the order of equal keys.

For bounded unsigned keys the compiler can build a histogram while generating them. The [runtime](runtime/stream_rank.h) checks the inferred range and falls back to ordinary stable ordering for unsuitable inputs. The [tests](tests/rank.boy) exercise a stateful generator, reversed ties and a sparse range.

## Language and safety

- `job` declares an entry point. Arguments and results have type `U`. Multiple source files form one C translation unit in command-line order. Give global declarations unique names and declare helper functions before calling them.
- `each i in expression { … }` evaluates its bound once, converts it to `U` and visits indices from zero up to the exclusive bound. Braces are required.
- `vec T v(count);` creates a zeroed vector for the current request. Use a single type name for `T`. Direct `v[index]` access evaluates the index once and terminates the process on a bounds error. Avoid shadowing vector names.
- `U`, `I`, `Z`, `B` and `F` mean `uint32_t`, `int32_t`, `uint64_t`, `uint8_t` and `double`. Expressions, conversions, structs, ordinary functions and pointers follow C11 rules. Unsigned 32-bit arithmetic wraps. Signed overflow and invalid shifts remain undefined.
- C comments are accepted. Preprocessor directives, digraphs, trigraphs and line splices are rejected. Use direct `v[i]` syntax if a parenthesized subscript is ambiguous. The frontend reserves `job`, `each`, `vec`, `rank` and the prefix `__ra_`. A source file can contain up to 1 MiB and 256 levels of nesting.

**Compile and run trusted code only.** The [frontend](compiler/frontend.c) recognizes direct vector subscripts lexically. Raw arrays, pointer aliases, casts, pointer arithmetic and pointers passed to helpers do not get automatic bounds checks. The C backend checks types, and diagnostics can differ between backends. Programs have ordinary native process privileges.

The runtime serves requests serially. `alloc(bytes)` returns zeroed, 16-byte-aligned storage. The runtime clears and reuses storage after each answer and may retain large blocks. Never free these allocations yourself or keep pointers to them across requests.

For compatibility jobs, the [runtime header](stdlib/goodboy.h) brings the [standard library](stdlib/api.h) and [stable index ordering](runtime/order.h) into scope. The library includes buffers, matrices, binary grids, big integers, text codecs and calendar functions.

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

The [native driver](compiler/native.c) passes the full generated module to TinyCC through libtcc in memory. Every development build checks and links the program again. The driver needs /proc and an installation path without commas, colons, double quotes, backslashes or line breaks. Development executables depend on the kit's musl loader and shared library at their installed paths. Release builds use GCC's C backend, GNU assembler and linker, and static musl. By default, each release build unpacks the XZ-compressed optimizer archive into a temporary directory beside the output and cleans it up on exit. Set `GOODBOY_PACK=0` when creating the kit to keep these tools unpacked.
