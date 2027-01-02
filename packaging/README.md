<img src="../logo.svg" width="104" alt="Goodboy">

# Goodboy source kit

Goodboy is an experimental, statically typed language with a native toolchain. The compiler lowers programs to C11 and can derive implementations for bounded searches and incremental computations.

## Build and run

From the unpacked directory, use a POSIX shell, Make and a C11 compiler with 128-bit integer support.

```sh
make kit
printf '2 + 3 * 4\n' | build/goodboy run examples/calc.boy
build/goodboy release build/calc examples/calc.boy
printf '7 * 6\n' | build/calc
```

The two calculations print `14` and `42`. Keep the toolchain files together in `build/`. The compiled calculator runs on its own.

## Documentation

Start with the [programming guide](../GUIDE.md). Use the [language reference](../LANGUAGE.md) for semantics and the [command reference](../COMMANDS.md) for tool options. To inspect a verified implementation, run `build/goodboy run --explain examples/cartons.boy`. The trace goes to standard error.

## Tests

Run `make docs-test` to check the examples and `make test` for the core suite. Python-based tests require Python 3.11 or later. The [development repository](https://github.com/catoncat/goodboy) also contains the full research archive and benchmark harness.
