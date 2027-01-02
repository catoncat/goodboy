# Goodboy command reference

Run `make` from the source directory. The examples use `build/goodboy`. In the command tables, `goodboy` refers to that driver. Use `build/goodboy --version` to identify the installed toolchain.

[Compile and run](#compile-and-run) · [Planning](#generating-plans) · [Derivation](#deriving-bounded-functions-from-program-behavior) · [Learning](#learning-from-examples) · [Search memory](#reusing-experience-in-search)

## Compile and run

```sh
build/goodboy check examples/calc.boy
printf '7 * 6\n' | build/goodboy run examples/calc.boy
build/goodboy release build/calc examples/calc.boy
printf '7 * 6\n' | build/calc
```

For ordinary programs a successful check is silent. Both runs print `42`. For a multi-file program, pass an entry file with [source dependencies](LANGUAGE.md#source-dependencies) or list the files together. Pass arguments to the program after `--` when using `run`.

| Command | Behavior |
|---|---|
| `goodboy check FILE.boy …` | Type-check a program or verify a specification without building an executable. |
| `goodboy observe SPEC.boy …` | Stream finite relations as input for a typed research program. |
| `goodboy check --method=METHOD.boy SPEC.boy` | Compile and execute a trusted [search method](METHODS.md#write-a-method-in-goodboy) and verify its proposed grouping. Also available with `build`, `release`, `run` and `emit`. Use `--labels=FILE` to verify a saved result instead. |
| `goodboy derive [OPTIONS] FILE.boy` | Write reusable hypotheses for an `early` or `start` specification to standard output. See [discovery methods](METHODS.md) for search, verification and transfer options. |
| `goodboy run FILE.boy … [-- ARGS …]` | Make a development build in a temporary directory, run it with standard input and clean up on exit. |
| `goodboy emit FILE.boy …` | Print generated C for inspection of bounds checks and type diagnostics. |
| `goodboy build OUTPUT FILE.boy …` | Create a development build and replace OUTPUT atomically on success. |
| `goodboy release OUTPUT FILE.boy …` | Create an optimized build with separate rounding of floating-point multiplication and addition. |
| `goodboy wasm OUTPUT.wasm FILE.boy …` | Build a WebAssembly command for WASI Preview 1 with Zig. |
| `OUTPUT --test FILE …` | For a [job program](LANGUAGE.md#job-programs), run each line against its expected result and exit with a nonzero status on the first error. |

Place compiler options before the first source path. For `build` and `release`, put the output path before these options. Diagnostics and `--explain` output go to standard error.

```sh
build/goodboy check --explain examples/cartons.boy
build/goodboy build build/parcels --history=batch examples/parcels.boy
printf '132?-?1\n' | build/parcels
```

The first command shows the candidate formula, the failure of an earlier guess and the domain checked. The second builds a reference implementation that recomputes the charge after every edit. The last command prints `16`, `4` and `12`. See [discovery options](LANGUAGE.md#limits-and-comparison-modes) and [history options](LANGUAGE.md#compilation-modes-cost-and-verification) for the guarantees of each mode.

### WebAssembly

Use `goodboy wasm OUTPUT.wasm FILE.boy …` for ordinary source files.
The optional target requires Zig on the build machine. Set `ZIG` to the
executable path if it is outside `PATH`. The target uses Zig's C compiler,
a 32-bit address space and a 2 MiB stack. Tested with Zig 0.14.1.
Keep large collections on the heap. Calls to `temp_file()` and `cpu_us()`
fail explicitly on this target.

[The JavaScript host](tools/wasm/stdio.js) runs a compiled command in a
fresh instance with arguments, standard input, output and diagnostics.
It exposes no directory, clock, network or environment. A command runs
synchronously. Put long runs on a worker to keep a page responsive.

```sh
build/goodboy wasm build/calc.wasm examples/calc.boy
node -e 'const run = require("./tools/wasm/stdio.js")
const mod = new WebAssembly.Module(require("fs").readFileSync("build/calc.wasm"))
const result = run(mod, [], "7 * 6\n")
process.stdout.write(result.stdout)
process.stderr.write(result.stderr)
process.exitCode = result.code'
```

Run `sh tests/wasm/check.sh` to compare native and WebAssembly output,
including binary strings, failures and the complete record of two
diverging market histories.

### Linux ARM64 builds

The native Linux ARM64 development toolchain reads and checks every source file on each build. It stores integer constants separately. The toolchain can cache the linked layout in `OUTPUT.gbo`, omitting the contents of the integer pool. When generated code, pool length, installation path and toolchain identity all match, the compiler inserts the current constants into the layout and writes a complete executable. Programs with no integer constants can also reuse the layout. Keep the installed toolchain directory unchanged and build in a trusted directory. Reserve `OUTPUT.gbo` for the compiler and use distinct output paths for parallel builds. If the toolchain was replaced in place or the cache may be corrupt, delete this file to force a fresh link. Release builds generate optimized code separately using the constants from the source.

## Generating plans

Use the [problem interface](design/ACTION.md#defining-a-problem) to declare possible starting states, actions, observations and a goal. Choose a new output path for each generated file.

| Command | Result |
| --- | --- |
| `goodboy plan [--memory FILE] OUTPUT.boy SOURCE … [-- ARGS …]` | Solve with the given arguments and save a standalone program in Goodboy. |
| `goodboy controller [--memory FILE] OUTPUT SOURCE …` | Compile a solver that takes the public arguments at startup and executes the policy. |
| `goodboy emit --read-experience MEMORY` | Validate a saved planning policy and print its numeric representation. |
| `goodboy practice [--size\|--behavior] [--report] OUTPUT SOURCE …` | Compile a program that measures alternative search methods. |
| `goodboy remember < LESSONS > MEMORY` | Read practice results and write a search policy. |

A plan must work for all scenarios consistent with the observations. Run the [ferry example](design/ACTION.md) to compare a generated program with a controller. An exit status of **3** means the search proved that no plan can guarantee success within the deadline. Status **4** leaves the answer unknown because a search or output limit was reached. In either case `plan` leaves the destination absent. A saved memory can change search cost. The planner still checks the plan against the current rules. See [learning from practice](design/PRACTICE.md).

## Deriving bounded functions from program behavior

The `fit` command takes a deterministic program that reports an integer for each pair of integer inputs. The program receives an entry number as a command-line argument. It reads `x` and `y` on successive lines of standard input and writes one decimal integer per pair. Use only trusted sources because this command compiles and runs the input program. The following example derives a standalone program from the fourth observation of a scheduling application.

```sh
make -s kit
D=$(mktemp -d)
build/goodboy fit "$D/legs.boy" 28 4 tests/native43/apps/first.boy
printf '%s\n' -5 3 6 -2 | build/goodboy run "$D/legs.boy"
```

The outputs are 8 and 10. The second argument is a radius R from 3 through 32. The evaluator caches every output on the integer square from −R to R along each axis. The first path gives the expression search only 12 rows at a time and replaces a sample when it finds a counterexample. It permits up to six guesses. If none succeeds, the built-in solver uses the **entire grid** to fit an integer function of the form `floor((a*x+b*y+c)/d)`. For every reading z, it requires `d*z ≤ a*x+b*y+c ≤ d*z+d−1`. This path tries positive denominators from 1 through 32 and requires all readings to have absolute value at most 2⁴⁰.

Both paths require agreement across the entire square. The compiler also compiles the generated program and compares the two executables' output line by line on the square. It writes to a new destination only after both checks pass. The generated `predict` function reports an error outside the square. Each integer pair must have an independent, stable answer. A single run cannot validate external state, randomness, event ordering or side effects.

The default search starts with a short ranking heuristic. If it finds no candidate, the toolchain also pairs subexpressions with `goodboy-search`. That search requires absolute coordinates at most 28 and absolute sample values at most 1,500,000,000. Set `GOODBOY_SEARCH` to the executable path of a trusted custom solver to replace the built-in search and disable the full-grid solver. It reads 12 rows of x, y and the observed value, and prints a single line with a prefix expression and attempt count. A question mark indicates no answer. Verification remains the same.

## Learning from examples

`goodboy induce grow DB OUTPUT.boy` reads 12 rows of triples and reports a candidate, attempt count, distinct column count, CPU microseconds and number of active concepts. DB is an existing, possibly empty, local file. A program is generated only if a candidate is found. Expressions use prefix notation with leaves `x y 0 1`. The binary operators `+ - * m n` denote addition, subtraction, multiplication, maximum and minimum, respectively. Unary `a` denotes absolute value. The length limit is 95. Induction and verification require every intermediate value to fit a signed 64-bit integer. The generated Goodboy program follows ordinary wrapping semantics. Sample agreement alone cannot establish correctness on other inputs.

`goodboy absorb grow DB TERM` reads 128 rows of triples with known answers. It rechecks the candidate before writing the updated library to standard output. Write to a different file and replace the original library only after success. Use independent verification cases. Parameterized substructures observed twice can enter later searches. Export ordinary function declarations with `goodboy vocabulary grow DB > learned.boy`. The caller explicitly saves the library. Normal builds write no experience to global directories.

### Inferring hidden state

`goodboy discover OUTPUT.boy PLAN` uses an interactive protocol to investigate the hidden state of unknown snapshots. It sends `S` to request a starting point or `A TOKEN INTEGER` to branch from a snapshot. The peer replies with a 32-character handle and the numerator and positive denominator of a fraction in lowest terms. Fields are space-separated. On success the command saves a standalone predictor and a probe plan. Use `goodboy calibrate PLAN N` to initialize N new snapshots over the same protocol. Initialization rows begin with `I`, followed by a handle and two or three rational values. Pass their integer components in order as command-line arguments to the predictor, then supply one new action per line. It prints the updated fractions on each line. The first gives the predicted reading. The command can fail when no model matches, a denominator is zero or a value exceeds an implementation limit.

### Ranking candidates

`goodboy dream` reads verified prefix expressions and their respective sets of 12 example rows. It generates an optional candidate ranking program. Save the output to a file and set `GOODBOY_POLICY` to select it during induction. It is disabled by default because accuracy fell on the first set of previously unseen tasks. All these commands run locally without an external model, Python or a network connection.

## Reusing experience in search

These experiments apply the prefix expressions above to integer problems with two inputs and a finite domain. Learning and search run locally without Python or a model service. Each input line contains three space-separated decimal integers `x y z`. Input coordinates must lie between −28 and 28 and readings between −1,000,000,000 and 1,000,000,000. Use trusted local data files. Stored state depends on the current searcher. Rebuild it from the lessons after upgrading the experimental version.

```sh
build/goodboy study rank - prior.db < lessons.txt
build/goodboy study merge - saved.db < lessons.txt 2> comparisons.csv
build/goodboy questions saved.db
build/goodboy reflect prior.db shorter.db active > proofs.csv
build/goodboy infer shorter.db answer.boy < sample.txt
```

- `study rank DB NEW [ROWS]` continues learning from `DB` or starts from scratch with `-`. Each practice task takes 128 rows by default. The allowed range is 128 to 3261 rows. The first 12 support guesses and all remaining rows are for verification only. After successful verification, the tool records counts in 42 categories of short subexpressions from the successful program, capped at 6 per category. To verify the entire square, supply all 3249 coordinates and answers after the first 12 rows and set `ROWS` to 3261. Row count alone does not guarantee coverage.
- `study merge DB NEW [ROWS]` looks for repeated search actions in practice tasks and checks at most 12 pairs per task. It may omit an action only if the paired actions agree everywhere on the square. A different search prefix restores ordinary search. `questions DB` picks up to two distinguishing coordinates from saved counterexamples for testing. Changing the observations can also make the next task harder.
- `reflect DB NEW active|random` starts from a count snapshot or from scratch and needs no external tasks. It proposes questions about potentially redundant actions in its own search and checks at most 640 pairs in full. `active` uses existing counterexamples to filter subsequent questions. `random` shuffles the initial hypotheses. Verification records go to standard output and statistics to standard error.
- `infer DB [OUTPUT.boy]` reads only 12 rows per task. Naming an output file limits it to one task. It writes the file only if a candidate matches the samples. Omit the filename for batch search. Set `GOODBOY_BUDGET` to limit attempts per task to a value from 4 through 16000. The four output columns are the candidate or `?`, attempt count, search CPU microseconds and agreement with the supplied data. During inference the last column concerns only the 12 rows. The generated program reads a pair of integers on two lines and prints a prediction. Verify the intended input domain independently before using it in an application.
- Learning and inference require new destination paths. Ordinary `build` and `release` commands neither read this experience nor learn automatically.

## Verifying a source kit

In an unpacked source kit, `sh tests/native43/language.sh` runs the [language regression tests](tests/native43/language.sh) using the built toolchain. If the original source archive is next to the unpacked directory, run the [independent test](tests/native43/offline.sh) below. It extracts a fresh copy, builds with the system C11 compiler, Make and shell tools under a `PATH` containing neither `python` nor `python3`, compiles and runs the `.boy` examples and language tests, and removes the temporary directory.

```sh
sh tests/native43/offline.sh ../goodboy-main.tar.gz
```
