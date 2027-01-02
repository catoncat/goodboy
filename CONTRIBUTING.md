# Contributing to Goodboy

Goodboy builds with a POSIX shell, Make and a C11 compiler with 128-bit integer support. The symbolic front end and the test suite also require Python 3.11 or later.

## Development build

```sh
make
build/goodboy check examples/ledger.boy examples/ledger_lib.boy
build/goodboy run examples/ledger.boy examples/ledger_lib.boy -- 'green tea' 125 3 cake 405 2
```

The ledger example should report a total of `11.85`. The [programming guide](GUIDE.md) covers build modes and the [language reference](LANGUAGE.md) defines the behavior of valid programs.

## Testing

Run the targets that cover your change from the repository root.

| Command | Coverage |
| --- | --- |
| `make invent` | Synthesize a search controller and pruning rules, then compare them with independent oracles |
| `make invent-extended` | Rebuild the sensor from prices and check the cost of reusing failed branches |
| `make derive` | [Derive actions and representations](METHODS.md#learning-the-actions-and-the-meaning-of-a-cell), rebuild search equations and test tree programs |
| `make inquiry` | Run [paired search experiments](METHODS.md#what-transferred-across-problems) with the native toolchain |
| `make discovery-test` | [Discovery methods](METHODS.md), independent oracles and hypothesis transfer |
| `make docs-test` | Local links and runnable examples in the guide and reference |
| `make test` | Compiler, runtime, standard library and discovery regressions |
| `make bench-test` | Benchmark regressions in the development repository |
| `make decide-test` | Action selection and questions under partial information |
| `make dual-test` | Editable histories and conditional plans |
| `make practice-test` | Learning from prior planning problems |
| `make world-test` | Versioned state, concurrent proposals, prediction feedback and long runs |
| `make quay-test` | Offline application tests and recorded interactions |
| `make bundle` | Build the portable source archive under `dist/` |

## Changes and bug reports

For a bug, include a minimal program, the command that reproduces it, the expected result and the actual output. For a new feature, describe its semantics and include tests for valid inputs, boundary cases and diagnostics.

Performance changes should include a reproducible baseline, compiler flags, the input distribution and measurements of the complete operation. If a transformation applies only under certain conditions, include a case that exercises the fallback.

Write documentation in English. Keep translations in separate files with a link to the English original.
