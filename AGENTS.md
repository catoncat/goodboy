# Goodboy development guide

## Build

Run `make` from the repository root. The compiler driver is `build/goodboy`. Use `make inquiry` to reproduce the native [discovery experiments](METHODS.md#what-transferred-across-problems).

```sh
make -s -j1
build/goodboy check examples/calc.boy
printf '2 + 3 * 4\n' | build/goodboy run examples/calc.boy
```

The last command should print `14`.

## Source layout

- `compiler/` contains the driver, front end, analysis passes and C11 code generator. The `kit` target also installs the support programs used by the driver.
- `runtime/` and `stdlib/` provide runtime support and the standard library.
- `examples/` contains standalone Goodboy programs. See [LANGUAGE.md](LANGUAGE.md) for their semantics.
- `tests/` contains regression tests and reference implementations. Experiment results live in `evidence/`.
- `packaging/` supplies the source distribution's README. The repository and source kit use the same Makefile. The distribution file list is in `tools/bundle.py`.

## Making changes

Add a small reproducer for a bug or a runnable example for a language feature. Keep the language reference and diagnostics in sync. For compiler optimizations, check evaluation order, overflow, bounds checks and side effects against the unoptimized program.

Use the [test targets](CONTRIBUTING.md#testing) relevant to the change. Test packaging changes by building the generated archive in an empty directory.
