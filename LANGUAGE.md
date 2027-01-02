# Goodboy 0.4.3-dev language reference

Goodboy compiles command-line programs and long-running executables that handle a stream of requests. Its compiler parses typed source files, resolves names, checks types and evaluation order, and translates checked operations to C11. Ordinary programs and jobs share the same syntax.

[Programs](#write-a-program) · [Types](#types-and-control-flow) · [Input and output](#input-output-and-data-processing) · [Ranking](#ranking-and-reduction) · [Discovery](#compile-time-implementation-discovery) · [Incremental computation](#aggregates-and-watch) · [Decisions](#decisions-under-uncertainty) · [Planning](#planning-from-rules-and-a-goal) · [Limits](#memory-and-current-limits) · [Jobs](#job-programs) · [Commands](#tools-and-protocols)

For a step-by-step introduction, see the [programming guide](GUIDE.md).

## Write a program

```text
fn main() {
    while true {
        let line = read_line();
        if eof() { break; }
        print(show(len(line)) + " bytes");
    }
}
```

Save this as `bytes.boy`. Run the following commands from the source directory. The first input line contains three bytes. The second is empty.

```sh
make -j2 kit
build/goodboy check bytes.boy
printf 'dog\n\n' | build/goodboy run bytes.boy
build/goodboy release build/bytes bytes.boy
```

A program has either one ordinary entry point or a set of named jobs. The two forms cannot be mixed. An ordinary entry point declared as `fn main()` exits with status 0 on normal completion. With `fn main() -> int`, the return value becomes the exit status. List the source files on the command line. The compiler registers all typed functions and records before checking them, so definitions in different files can refer to one another without forward declarations.

| Runnable example | Features |
|---|---|
| [Calculator](examples/calc.boy) | Recursive descent, record return values, arithmetic precedence and error recovery |
| [Line statistics](examples/tally.boy) | Standard input, short-circuit evaluation and byte iteration |
| [Ledger](examples/ledger.boy) and [calculations](examples/ledger_lib.boy) | Functions across files, arrays of records, integers and currency formatting |
| [Standings](examples/standings.boy) | Command-line arguments and stable sorting that preserves input order for ties |
| [Base conversion](examples/numeral.boy) | Integer reduction with a multiplier |
| [Parcel charges](examples/parcels.boy) | Append, query and undo with one batch function |

```sh
printf '2 + 3 * (9 - 4)\n1 / 0\n2 + 2\n' | build/goodboy run examples/calc.boy
build/goodboy run examples/ledger.boy examples/ledger_lib.boy -- 'green tea' 125 3 cake 405 2
build/goodboy run examples/standings.boy -- Moe 9 Rae 17 Cal 9
build/goodboy run examples/numeral.boy -- 2 110101
```

## Types and control flow

```text
struct Row { name: str, price: int, quantity: int }

fn total(rows: [Row]) -> int {
    var amount = 0;
    each i in len(rows) {
        amount = amount + rows[i].price * rows[i].quantity;
    }
    return amount;
}

fn main() {
    let rows = new Row[2u];
    rows[0u] = Row("tea", 125, 3);
    rows[1u] = Row("cake", 405, 2);
    print(show(total(rows)));
}
```

- `int` is a signed 64-bit integer. `u32` is an unsigned 32-bit integer. Decimal integer literals default to `int` and take the suffix `u` for `u32`. Write conversions explicitly as `int(x)` or `u32(x)`. Conversion to unsigned preserves the low 32 bits. Addition, subtraction and multiplication wrap at the type width. Integer division truncates toward zero, and division of the minimum signed value by −1 wraps. Division by zero terminates the program. Both operands of a shift must be `u32`, and the shift count must be below 32.
- `f64` is double precision. Decimal literals such as `0.125` and `42.0` require digits on both sides of the point. Exponent suffixes are currently unsupported. Operations include addition, subtraction, multiplication, division, negation, comparisons, `abs`, `sqrt` and `acos`. Use `f64(n)` to convert an integer. Floating-point to integer conversion checks the range before truncation. The input must be finite and in [0, 2³²) for `u32` or [−2⁶³, 2⁶³) for `int`.
- `bool` takes the values `true` and `false`. Conditions require a Boolean. The logical operators `&&` and `||` short-circuit. Arithmetic, comparison, bitwise and logical operators follow C precedence. Arguments and operands evaluate from left to right. Assignment determines the destination before evaluating the right-hand side.
- `str` is an immutable byte string supporting `+`, `==` and `!=`. Indexing yields a `u32` byte value. Double-quoted literals allow UTF-8 and escapes for backslash, quote, newline, carriage return, tab and the zero byte. Lengths and slices count bytes.
- `struct` defines a record. Pass values in field declaration order to construct one. Assignment copies records by value. Direct recursion that would require an infinitely large record is rejected. Indirect recursion through arrays is allowed.
- `new T[n]` allocates a fixed-length, zero-initialized array of type `[T]`. Lengths and indices are `u32`. Copies share the elements. All accesses are bounds checked, including through parameters, records and aliases. An out-of-bounds access terminates the program. Use `new [int][n]` for an array of arrays.
- `let x = ...;` fixes a binding. `var x: int = ...;` permits reassignment. Both require initialization. Type annotations are optional. A fixed array binding still permits element writes. Function parameters are local copies that can be reassigned. Blocks introduce scopes, and inner names can shadow outer names. Identifiers contain ASCII letters, digits and underscores, cannot start with a digit and are limited to 95 bytes.
- `if`, `else if`, `else` and `while` use braces. `each i in n` evaluates its upper bound once. The read-only `u32` index `i` starts at zero and stays below the bound. The language supports `break`, `continue`, recursion and `return`. For a function with a return value, the compiler must establish that all paths return. A loop may need an explicit return after it. Line comments use `//` and block comments use `/* … */`.

### Method calls and buffers

`s.observe(x)` is equivalent to `observe(s, x)`. The receiver evaluates once, before the other arguments. The compiler checks the call using the ordinary function name and signature. Records still pass by value. In this example, `before` still contains just one byte after the buffer grows and more bytes are appended.

```text
fn main() {
    let b = buffer(1u);
    b.append_byte(65u);
    let before = b.contents();
    b.append_text("BCD");
    print(before);
    print(b.contents());
}
```

The [statistics example](examples/summary.boy) combines these features. Run `build/goodboy run examples/summary.boy -- 2 4 4 4 5 5 7 9` to print `mean 5, stddev 2`.

## Input, output and data processing

| Functions | Behavior |
|---|---|
| `argc()`, `arg(i)` | Argument count and argument at index `i`, excluding the program name |
| `read_line()`, `eof()` | Strip LF or CRLF and preserve embedded zero bytes. The last line can omit the newline. `eof()` becomes true only when a read obtains no line. |
| `print(s)`, `write(s)` | Write a string. `print` appends a newline and flushes. |
| `len(x)`, `slice(s, a, b)` | Byte count of a string or length of an array. A slice covers the half-open interval `[a, b)`. |
| `parse(s)`, `show(n)` | Strictly parse a signed 64-bit decimal integer, or format an integer or double. Floating-point output uses up to 17 significant digits. |
| `byte(s, i)`, `chr(n)` | Read a byte, or construct a one-byte string from a value in 0 through 255. Zero is valid. |
| `buffer(n)`, `contents(b)` | Reserve initial capacity in a growable buffer, or take an immutable snapshot of the current prefix. |
| `trailing_zeros(x: u32) -> u32` | Count consecutive zero bits starting at the least significant bit. `trailing_zeros(0u)` returns 32. |
| `append_byte`, `append_text`, `append_number` | Append a byte, string or decimal `u32` to the first argument, a `Buffer`. |
| `temp_file()`, `file_write(f, s)`, `file_rewind(f)` | Open a temporary file, write a byte string or rewind for reading. |
| `file_read_line(f)`, `file_eof(f)`, `file_close(f)` | Read a line, check for end of file or close the file. All aliases share the open state. |

The checked standard library also provides [matrices and grids](compiler/bind_numbers.h), [sets and queues](compiler/bind_data.h), [JSON and text](compiler/bind_text.h), and [codecs, big integers, dates and files](compiler/bind_library.h). Each `GB_BIND` entry lists the source name, native symbol, return type, memory behavior, argument count and argument types in that order. `GB_ARRAY(TY_U32)` denotes `[u32]`. Assigning a handle shares the underlying object. Using an uninitialized or closed handle raises a runtime error.

## Scanning numbers and symbols

`scanner(s)` creates a `Scanner` over a string or slice at position 0. Passing or assigning it shares the read position. Call `scanner(s)` again on the same string to start over.

`next_token()` and `next_symbol()` both skip ASCII whitespace (bytes 9 through 13 and 32) and return `257u` at the end. `next_token()` consumes consecutive decimal digits as one token and returns `256u`. Otherwise it consumes one byte and returns its value. `next_symbol()` consumes exactly one non-whitespace byte, even a digit. A zero byte is ordinary data. `token_value()` holds the last decimal number read, wrapping as `u32`, and starts at zero. `offset()` counts all bytes consumed, including skipped whitespace.

```text
fn main() {
    let s = scanner("12 + 7");
    if s.next_token() == 256u { print(show(s.token_value())); }  // 12
    print(chr(s.next_symbol()));                                // +
    print(show(s.offset()));                                    // 4
}
```

## Byte strings of known length

Use `bytes` when the result length is known. The compiler evaluates the length once and allocates the final string. The body runs in increasing index order. Each `yield` must produce a `u32`. Values above 255 raise a runtime error. A zero length skips the body. The result becomes available as a `str` only after the statement completes.

```text
fn reverse_bytes(s: str) -> str {
    bytes out by i in len(s) { yield s[len(s) - 1u - i]; }
    return out;
}
```

The example reverses bytes, which works for binary data. [Another complete example](examples/upper.boy) converts only lowercase ASCII letters to uppercase, preserving every other byte. Use a `Buffer` when the result length is unknown.

## Ranking and reduction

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

`rank` generates `n` keys in order. It produces the keys in their original order and a complete permutation of indices sorted by ascending key, with stable ties. `rank keys, ids reverse by ...` reverses only the order within each tie. The compiler can derive coefficients for four updates at a time when it proves that the producer is equivalent to a single-variable recurrence `x = a*x + b` without extra side effects and that the key is the updated `x` or that value shifted right by a constant. This preserves every key and the final value of `x`. Other expressions run sequentially. Only a proven range may directly determine the size of a counting table. See [expression analysis](compiler/affine.h) and the [ranking runtime](runtime/proven_rank.h).

`fold` evaluates the initial value, count and multiplier once each, then executes the producer in index order. The initial value defaults to zero. Each step computes `acc = acc * factor + term` with 32-bit wrapping. The producer cannot read the partial accumulator, so the compiler can use four accumulators and merge them at the end. Other observable side effects retain their original order. Both statements require a final `yield`. A producer cannot jump out, return or nest another producer statement. The [reduction runtime](runtime/rc_fold.h) and [end-to-end comparisons](tests/recurrences.py) cover semantics that also hold with optimizations disabled.

## Compile-time implementation discovery

A warehouse packs 12 items per box. The program specifies which box counts qualify and which one to choose if several qualify.

```text
discover fn cartons(units: u32) -> u32 over (257u) {
    first boxes in 23u { boxes * 12u >= units }
}
```

In the [packing example](examples/cartons.boy), try changing the capacity to 16 without adjusting the search. With a capacity of 10, the largest of 23 candidates is 22 boxes. The compiler reports that 221 items have no solution. Raising the exclusive candidate bound to 27 covers the entire declared domain. The final call in the example uses 263 items outside the domain and needs 27 boxes at this capacity. Set the bound to 28 to run the entire example.

```sh
make -s -j1 kit
build/goodboy run --explain examples/cartons.boy
build/goodboy run --explain examples/settlement.boy -- 10 2
build/goodboy check --explain examples/labels.boy
sh tests/native43/discovery.sh
```

For the original packing rule, the initial guess allocates one box per item. Two items fit in one box. That counterexample leads to the formula `(units + 11u) / 12u`. The proposal algorithm sees five inputs. The verifier checks all 257. For 263 items, outside the verified domain, the original condition still yields 22 boxes.

### Declaration semantics

- A `discover fn` takes 1 to 4 `u32` parameters and returns a `u32`. List the `over` bounds in parameter order as positive decimal literals with a `u` suffix. Each axis starts at zero and excludes its upper bound. The product of the bounds cannot exceed 4096. If any argument is outside the domain, execution uses the original function body. The four-parameter limit applies to the signature enumerated at compile time. All 32 bits of a single argument may influence the result.
- An ordinary body in this fragment permits immutable `let` bindings, braced `if` and `else` branches, `return`, and `u32` and Boolean expressions. Wrapping, comparison, short-circuit and error ordering follow the usual rules. Calls, reassignment, array access and external effects are forbidden. If a runtime error can occur inside the domain, the entire function retains its original implementation. Equivalence guarantees only that the written rules are followed.
- Alternatively, the body may consist of `first name in bound { condition }`. The local `u32` variable must have a different name from every parameter. Candidates run in order from zero through the bound minus one. The first success returns that candidate without evaluating later predicates. The bound must be a literal from 1 through 4096. Its product with the number of domain points cannot exceed 1,048,576. Every in-domain input must have an answer. An error before success or a missing answer produces a compile-time diagnostic identifying the input and candidate. Outside the domain, evaluation still proceeds sequentially and a missing answer raises a runtime error.
- `check`, `emit`, `build`, `release` and `run` share a front end. The scalar proposal algorithm sees only the samples it receives. The compiler independently evaluates the source and checks each input. A single mismatch rejects a formula. The generated program contains only the selected implementation and any necessary original paths.

The compiler can also try alternative implementations of an existing pure function.

```text
discover fn fee(zone: u32, days: u32) -> u32 over (7u, 22u) {
    let base = days * 3u;
    if zone < 3u { return base; }
    return base + 9u;
}
```

[Label layout](examples/labels.boy) illustrates another choice. When no sufficiently small formula is available, the compiler can verify every candidate a binary search would visit. A possible exception or incorrect split disqualifies that plan. [Settlement dates](examples/settlement.boy) can have several disjoint sets of valid days. The compiler tries to infer a stride from prediction errors. It skips days only after checking at every domain point that the search still visits the first solution. The cost estimate covers the whole domain. Sequential search may run faster if actual inputs tend to have early answers.

### Limits and comparison modes

Place the options before the source filenames. For `build` and `release`, put the output filename first. Explanations go to standard error.

| Option | Behavior |
|---|---|
| `--explain` | Report guesses, counterexamples, revisions, verification scope and final choice. Long expressions may be truncated. |
| `--discovery=source` | Run the original rules and retain compile-time checks for `first`. Compute the tuple charges described below in batch mode. |
| `--discovery=once` | Allow only the initial guess at a formula or tuple state. Disable revisions. |
| `--discovery=passive` | Add only the first mismatch on each round. Omit nearby observations and axis endpoints. Use the initial formula and counter strategies. |
| `--discovery=basic` | Allow active observations and revisions. Disable the additional search plans and weighted states. |
| Default | Allow formulas, verified alternative search orders and both tuple representations described below. |

Each checked pure function may contain at most 4096 internal instructions. A compilation budgets an estimated 128 million instructions for interpreting the source and 64 million additional operations for selected verification steps. Ordinary optimizations can fall back to the source. Failure to finish a mandatory `first` check rejects compilation. A fit uses at most 96 distinct observations and 12 proposal rounds, with up to 160 nodes per candidate. Installation limits the nodes needed to produce the return value. The cap is one less than the source instruction count for an ordinary function and 48 nodes for `first`. These limits do not bound elapsed time.

## Aggregates and `watch`

[Parcel charges](examples/parcels.boy) depend on arrival order. Each pair consisting of an earlier parcel of weight `a` and a new parcel of weight `b` adds `a * (b + 1u)` to the bill. Start with a function that computes the result over a complete array.

```text
fn fees(items: [u32]) -> u32 {
    return sum b in items {
        sum a in before b { a * (b + 1u) }
    };
}

fn main() {
    watch bill = fees with undo;
    append bill, 1u;
    append bill, 3u;
    append bill, 2u;
    print(show(bill));    // 16
    undo bill;
    print(show(bill));    // 4
    append bill, 1u;
    print(show(bill));    // 12
}
```

`fees(items)` remains callable directly. `watch bill = fees` creates an independent, empty history. Reading `bill` returns the `u32` result of applying `fees` to the current history. `append bill, expr;` evaluates `expr` before appending an event, so `append bill, bill;` appends the reading from before the update. Declare `with undo` to enable `undo bill;`. Each undo removes the most recent outstanding append. It has no effect on an empty history.

`bill` is a read-only binding scoped to its block. `let saved = bill;` stores an ordinary number. Subsequent appends leave it unchanged, and `undo saved;` cannot operate on the original history. Producers in `rank`, `fold` and `bytes` cannot declare or update a `watch`.

### Correcting an earlier event

Change the declaration to `watch bill = fees with edits;` to support appends, corrections and removal of the last event. Indices start at zero. Place the following code inside `main` and reuse `fees` above.

```text
watch bill = fees with edits;
append bill, 7u;
append bill, 5u;
print(show(bill));         // 42
replace bill, 0u, 11u;
print(show(bill));         // 66
undo bill;
print(show(bill));         // 0
```

`replace` evaluates the index and then the new value, once each. It then checks the index and replaces the event. Both operands must be `u32`. An invalid index raises an error. `undo` removes the current last event and leaves earlier corrections in place. It does nothing on an empty history. After each change, the reading equals the result of running the original function from scratch. The compiler may maintain a few totals or partition the history into intervals and update only the affected parts. It retains the event values for future edits. An aggregate proven pure may be recomputed if no compact plan is available. Definitions outside the recognized pure fragment are rejected. See [editable computations](design/EDITS.md).

### Ranges and empty results

An outer `in items` visits elements in increasing index order and binds each element value. An inner `in before b` visits all elements strictly before the current position. Even two parcels of equal weight have an order. Each deeper range must refer to the immediately enclosing binding. Nested bindings must have distinct names.

| Form | Combination | Empty range |
|---|---|---:|
| `sum x in items { expr }` | Addition | `0u` |
| `product x in items { expr }` | Multiplication | `1u` |
| `maximum x in items { expr }` | Unsigned maximum | `0u` |
| `parity x in items { expr }` | Bitwise exclusive OR | `0u` |

The current aggregate form requires a function taking `[u32]` and returning `u32`, with a single statement that returns the aggregate expression. Permitted expressions use decimal `u32` literals, event values, parentheses and binary `+ - * & | ^` with the usual precedence and 32-bit wrapping. Aggregate ranges may nest up to 12 levels deep.

`watch` also recognizes [ordinary loops](tests/native43/loops.boy). Initialize one accumulator, then use one to four nested `each` loops over positions. The outer bound is `len(items)` and each inner bound is the immediately enclosing index. The innermost loop executes only `t = t + expr;`, `t = t * expr;` or `t = t ^ expr;` with initial values `0u`, `1u` or `0u`, respectively. The function ends by returning `t`. Expressions may read only constants and elements at bound positions. The parsed right-hand side must match the required shape. For example, to add the result of an exclusive OR, write `t = t + (items[i] ^ items[j]);`. An ordinary function with a different shape remains directly callable.

### Inferring state for ordered event tuples

[Event charges](examples/event_charges.boy) uses three nested loops to enumerate all triples of events with strictly increasing positions. The author supplies a charge function and a batch calculation over the whole history. The running program can append, query and undo.

```text
fn charge(open: u32, confirm: u32, refund: u32) -> u32 {
    if refund != 3u || confirm != 2u { return 0u; }
    if open == 0u { return 7u; }
    if open == 1u { return 11u; }
    return 0u;
}
fn bill(xs: [u32]) -> u32 {
    var fee = 0u;
    each i in len(xs) {
        each j in i {
            each k in j {
                fee = fee + charge(xs[k] % 4u, xs[j] % 4u, xs[i] % 4u);
            }
        }
    }
    return fee;
}
```

```sh
printf '023-13\n' | build/goodboy run --explain examples/event_charges.boy
```

The readings are 0, 0, 0, 7, 0, 0 and 7. Initially the compiler retains no prefix information. The triple `[0,2,3]` exposes a missing charge of 7. The suffix `[2,3]` distinguishes different opening events, and `[3]` distinguishes confirmed openings, producing four prefix classes. Two weighted sums suffice to represent them. One sums the charges for openings still eligible for future combinations. The other sums the charges for confirmed combinations. The running bill is separate. A new refund can complete every eligible combination. The compiler infers the state and the order of updates.

This form requires two to four nested strict-prefix loops and an additive accumulator initialized to zero. The charge function uses the ordinary pure body described above. Arguments appear in chronological order. Each takes an element of the same array modulo a shared literal from 1 through 16. The compiler attempts inference only when the modulus raised to the nesting depth is at most 4096. At each depth, prefixes must remain distinguishable if any suffix can expose a difference in charges. The compiler may represent a prefix jointly with several weighted quantities. It permits up to 63 auxiliary quantities and 2048 weighted transitions. All arithmetic wraps as `u32`.

Every plan must reproduce the output for every possible tuple. On append, updates add contributions from deepest to shallowest so that the same event cannot occupy two positions. On undo, they subtract from shallowest to deepest to restore each dependency before use. Every newly created subsequence ends in the appended event, so the updates hold for every history length that fits in memory. With successful inference, only a version supporting undo also stores each appended event. If the tuple domain, state or transition count exceeds the limits, if the charge might raise an error, or if a comparison mode such as `--history=batch` or `--history=source` is selected, the program keeps the events and recomputes the batch definition. This fallback applies only to recognized pure tuple charge loops.

### Compilation modes, cost and verification

The default mode tries to derive update formulas and checks the equations for an empty history and for one append. For parcel charges, the compiler can keep the total weight. Each new charge equals the previous weight times `b + 1u`. The program then adds `b` to the weight. Undo restores the old weight before subtracting the charge. Sums and exclusive ORs allow inverse updates. Products and maxima use a log to restore old values.

Update cost depends on the expression. [This three-level example](tests/native43/hiddenB.boy) needs the maximum squared difference between a new reading and earlier readings. The compiler keeps a log of the input and scans the strict prefix on arrival. Such an inner `maximum`, `product` or `parity` can use its own event and the immediately enclosing event. It cannot contain another aggregate. Multiple terms can [share a scan](tests/native43/deferred.boy). With n existing events a scan costs O(n), so n successive appends cost O(n²) in total. This path stores events even without undo. The log grows with history length and reuses allocated capacity after an undo.

Put options before the first source file. For `build` and `release`, specify the output path first. Select at most one `--history` mode. The default is to infer updates.

| Option | Behavior |
|---|---|
| `--explain` | Print state, update relations, log words per event and terms requiring scans to standard error. For small expressions the compiler also looks for short illustrative histories with identical current readings and different future readings. |
| `--history=source` | Maintain only aggregates explicit in the source. Compilation fails if an inner aggregate needs an outer event that has yet to arrive. Compare the [explicit total weight example](tests/native43/explicit.boy). |
| `--history=batch` | Store events and recompute the original batch function after each edit to check results. The function must still belong to the recognized pure fragment. |
| `--history=tree` | For comparisons with `with edits` only. Disable position-based differences and direct splitting of prefix products. Try a tree combining ordered positions. Recompute if the representation exceeds the budget. |

For ordinary aggregate expressions with append alone or with undo, the default mode reports an error if it cannot prove the update or if inference exceeds the budget. The [cross-level dependency example](tests/native43/unproved.boy) runs in batch mode. Neither declaration automatically switches to batch recomputation. The `with edits` form uses separate inference and also recomputes in batch mode when given `--history=source`.

```sh
make kit
build/goodboy check --explain examples/parcels.boy
printf '132?-?1\n' | build/goodboy run examples/parcels.boy
build/goodboy build build/explicit --history=source tests/native43/explicit.boy
build/goodboy release build/replay --history=batch examples/parcels.boy
printf '132?-?1\n' | build/explicit
printf '132?-?1\n' | build/replay
```

In these examples `?` queries the current value and `-` undoes the last append. Each line also produces a final reading. All three programs print `16`, `4` and `12` in order.

In an unpacked source kit, `sh tests/native43/language.sh` runs the [language regression tests](tests/native43/language.sh) using the built toolchain. If the original source archive is next to the unpacked directory, run the [independent test](tests/native43/offline.sh) below. It extracts a fresh copy, builds with the system C11 compiler, Make and shell tools under a `PATH` containing neither `python` nor `python3`, compiles and runs the `.boy` examples and language tests, and removes the temporary directory.

```sh
sh tests/native43/offline.sh ../goodboy-0.4.3-dev.tar.gz
```

## Decisions under uncertainty

A `decide` declaration defines a function that chooses the next step from the evidence available now. Declare facts, the cost of asking about them and the conditions that allow each action. The compiler enumerates possible worlds and builds a question policy for each budget. A call looks up the result in a table.

```text
decide expose {
    fact clear;
    fact locked;
    fact transient;
    fact lamp;

    ask locked cost 1;
    ask lamp cost 1;
    ask clear cost 2;
    ask transient cost 3;

    act burst when clear && locked && transient;
    act deep when clear && locked && !transient;
    act align when clear && !locked;
    act flat when !clear && lamp;
    act dark when !clear && !lamp;
}

fn main() {
    print(expose(0u, 0u, 0u, 3u, 3u));  // ?locked
    print(expose(0u, 1u, 0u, 3u, 2u));  // ?clear
    print(expose(2u, 1u, 0u, 3u, 0u));  // align
}
```

In this sequence the lamp is unavailable. After learning that tracking is unlocked, the program asks about the sky. A clear sky makes alignment possible.

Pass one `u32` per fact in declaration order, followed by the remaining budget as a `u32`. The function returns a `str`. The caller obtains the answer from the appropriate party, subtracts the actual cost and calls again with the updated information. The declaration cannot inspect private state, execute transactions, read devices or invoke a model.

| Argument | Meaning |
|---|---|
| `0u` | Unknown. Can be queried if an `ask` exists and the budget covers it. |
| `1u` | Known false. |
| `2u` | Known true. |
| `3u` | Unknown and currently unavailable. Both values remain possible. |

- The function returns the name of the first action allowed in all remaining worlds. If no action is certain, `?name` recommends a question. A bare `?` means no available question improves the outcome, or a fact argument is out of range.
- Declare 1 to 6 facts with `fact`, followed by questions and 1 to 12 actions. Each fact permits at most one `ask` with an integer literal cost from 1 to 15. Conditions may contain fact names, `true`, `false`, `!`, `&&`, `||` and parentheses. Budgets above 15 are capped at 15.
- The compiler gives equal weight to every assignment of the unknown facts. It maximizes the number of worlds in which the policy can eventually justify an action, then minimizes total question cost across all worlds. Ties between questions go to the first `ask` in declaration order. The policy may ask nothing, and some branches may end in `?`. Use `build/goodboy check --explain` to inspect state counts and table size.
- The author must supply reliable facts and complete action conditions. The proof does not automatically account for correlated facts, incorrect answers, changing conditions or conflicting requirements. Even a good question can go unanswered if an instrument is unavailable. The caller must recheck conditions before acting.

The standalone [observatory program](examples/observatory.boy) uses the same mechanism to schedule a telescope. Run `make decide-test` to check declarations and generated programs against an independent evaluator. See [measurements and limits](tests/decide43/README.md).

## Planning from rules and a goal

A problem definition consists of an ordinary `struct State` and five functions. `problem` specifies the number of scenarios, the number of actions and the time limit. `initial` supplies each possible starting state. `goal` tests completion, `label` names actions and `step` describes the result of one action. The author can omit `main` and leave action selection to the planner. The toolchain supplies `blocked`, `act` and `observe`. Only answers from `observe` can distinguish scenarios.

The [ferry example](examples/action_ferry.boy) must guarantee delivery by the deadline with as few questions as possible. Given ten minutes, it goes straight to the pickup point. With nine, it must check the tide. With eight, it cannot guarantee delivery.

```sh
d=$(mktemp -d)
build/goodboy controller "$d/ferry" examples/action_ferry.boy
"$d/ferry" 10
printf 'falling\n' | "$d/ferry" 9
"$d/ferry" 8 || test "$?" -eq 3
build/goodboy plan "$d/nine.boy" examples/action_ferry.boy -- 9
printf 'rising\n' | build/goodboy run "$d/nine.boy"
```

`controller` generates a standalone executable that solves the problem at startup using the public arguments for that run. `plan` solves it during generation and writes ordinary `.boy` source containing neither the world model nor the search algorithm. Both may act only on declared visible information. The caller executes `do` commands and answers `ask` prompts until it receives `done`. Exit status 3 means no guaranteed solution exists. Status 4 means the search exceeded its capacity. Neither case starts execution of the plan. See the [author interface and guarantees](design/ACTION.md).

The optional `practice` command compiles a problem definition into a practice program. For each input it produces a row of measured costs for different search methods. `remember` learns a small decision tree from these rows. With `plan --memory FILE` or `controller --memory FILE`, the tree selects only which search method to try first. Each new plan still requires a proof under the current rules. See [search experience and its limits](design/PRACTICE.md).

## Memory and current limits

Ordinary programs allocate from a process-local arena. Where the compiler proves temporary data cannot survive into the next iteration, it reuses storage in a loop, including temporary lines allocated by helper functions. It conservatively retains storage when a call may save a reference through an array or record parameter, or write a string, array or record outside the local scope. Early returns preserve valid results. There is no tracing garbage collector. Long-lived data and loops where reuse cannot be proven safe may continue to consume memory. Job mode resets the arena after each request. Reclaiming a region automatically closes its temporary files. Call `file_close` explicitly for long-lived files.

The compiler propagates allocation information through the call graph. Mutually recursive functions with no path to an allocation need no arena checkpoints. A buffer created with a fixed binding inside a loop can be reclaimed at the end of the iteration. If a reference is assigned to an outer variable or passed to a function that might retain it, the compiler preserves the storage.

Static checks run before execution. `goodboy check` needs no C compiler. Native code generation still uses a C backend. User-defined generics, module imports and a package manager are currently unsupported. The compiler allows up to 1 MiB per source file, 1024 top-level definitions and 64 parameters per function. Expression and block nesting are also bounded. Compilation provides no isolation for untrusted code.

## Job programs

A `job` takes one to three `u32` arguments and returns a `u32`. One program can define several jobs. The following example takes the median of three readings. See [median.boy](examples/median.boy) for the full program.

```text
job median(a: u32, b: u32, c: u32) -> u32 {
    let readings = new u32[3u];
    readings[0u] = a;
    readings[1u] = b;
    readings[2u] = c;
    rank value, order by i in len(readings) { yield readings[i]; }
    return value[order[1u]];
}
```

```sh
make kit
build/goodboy build build/sensor examples/median.boy
printf 'median 19 200 21\n' | build/sensor
build/sensor --test examples/median.test
```

The query prints `00000015`, or 21 in decimal. A successful test command exits silently.

## Tools and protocols

| Command | Behavior |
|---|---|
| `goodboy check FILE.boy …` | Check names, types and scopes across all source files without invoking the C backend. |
| `goodboy run FILE.boy … [-- ARGS …]` | Make a development build in a temporary directory, run it with standard input and clean up on exit. |
| `goodboy emit FILE.boy …` | Print generated C for inspection of bounds checks and type diagnostics. |
| `goodboy build OUTPUT FILE.boy …` | Create a development build and replace OUTPUT atomically on success. |
| `goodboy release OUTPUT FILE.boy …` | Create an optimized build with separate rounding of floating-point multiplication and addition. |
| `OUTPUT --test FILE …` | Run each line against its expected result and exit with a nonzero status on the first error. |

The native Linux ARM64 development toolchain reads and checks every source file on each build. It stores integer constants separately. The toolchain can cache the linked layout in `OUTPUT.gbo`, omitting the contents of the integer pool. When generated code, pool length, installation path and toolchain identity all match, the compiler inserts the current constants into the layout and writes a complete executable. Programs with no integer constants can also reuse the layout. Keep the installed toolchain directory unchanged and build in a trusted directory. Reserve `OUTPUT.gbo` for the compiler and use distinct output paths for parallel builds. If the toolchain was replaced in place or the cache may be corrupt, delete this file to force a fresh link. Release builds generate optimized code separately using the constants from the source.

Job input consists of the entry name and decimal arguments separated by spaces, ending with a newline. Each answer is eight lowercase hexadecimal digits, flushed immediately. A test line adds an expected result after the arguments. Use decimal without a leading zero or hexadecimal with a `0x` prefix. A leading zero denotes octal. Test files must be nonempty. Keep each line within 511 bytes including the newline.

The standard library builds with the toolchain. Its entry point is [goodboy.h](stdlib/goodboy.h). It includes byte buffers, stable index sorting, counting tables, priority queues for small windows, matrix multiplication, binary grids, decimal big integers, byte-oriented regular expressions, streaming JSON, SHA-256, dates and text processing. See the [standard library headers](stdlib/api.h) and [sorting interface](runtime/order.h) for APIs and limits. Individual projects define their own pseudorandom sequences, word generation and checksum formulas.

## Deriving bounded functions from program behavior

The experimental `derive` command takes a deterministic program that reports an integer for each pair of integer inputs. The program receives an entry number as a command-line argument. It reads `x` and `y` on successive lines of standard input and writes one decimal integer per pair. Use only trusted sources because this command compiles and runs the input program. The following example derives a standalone program from the fourth observation of a scheduling application.

```sh
make -s kit
D=$(mktemp -d)
build/goodboy derive "$D/legs.boy" 28 4 tests/native43/apps/first.boy
printf '%s\n' -5 3 6 -2 | build/goodboy run "$D/legs.boy"
```

The outputs are 8 and 10. The second argument is a radius R from 3 through 32. The evaluator caches every output on the integer square from −R to R along each axis. The first path gives the expression search only 12 rows at a time and replaces a sample when it finds a counterexample. It permits up to six guesses. If none succeeds, the built-in solver uses the **entire grid** to fit an integer function of the form `floor((a*x+b*y+c)/d)`. For every reading z, it requires `d*z ≤ a*x+b*y+c ≤ d*z+d−1`. This path tries positive denominators from 1 through 32 and requires all readings to have absolute value at most 2⁴⁰.

Both paths require agreement across the entire square. The compiler also compiles the generated program and compares the two executables' output line by line on the square. It writes to a new destination only after both checks pass. The generated `predict` function reports an error outside the square. Each integer pair must have an independent, stable answer. A single run cannot validate external state, randomness, event ordering or side effects.

The default search starts with a short ranking heuristic. If it finds no candidate, the toolchain also pairs subexpressions with `goodboy-search`. That search requires absolute coordinates at most 28 and absolute sample values at most 1,500,000,000. Set `GOODBOY_SEARCH` to the executable path of a trusted custom solver to replace the built-in search and disable the full-grid solver. It reads 12 rows of x, y and the observed value, and prints a single line with a prefix expression and attempt count. A question mark indicates no answer. Verification remains the same.

## Experimental commands and verification limits

`goodboy induce grow DB OUTPUT.boy` reads 12 rows of triples and reports a candidate, attempt count, distinct column count, CPU microseconds and number of active concepts. DB is an existing, possibly empty, local file. A program is generated only if a candidate is found. Expressions use prefix notation with leaves `x y 0 1`. The binary operators `+ - * m n` denote addition, subtraction, multiplication, maximum and minimum, respectively. Unary `a` denotes absolute value. The length limit is 95. Induction and verification require every intermediate value to fit a signed 64-bit integer. The generated Goodboy program follows ordinary wrapping semantics. Sample agreement alone cannot establish correctness on other inputs.

`goodboy absorb grow DB TERM` reads 128 rows of triples with known answers. It rechecks the candidate before writing the updated library to standard output. Write to a different file and replace the original library only after success. Use independent verification cases. Parameterized substructures observed twice can enter later searches. Export ordinary function declarations with `goodboy vocabulary grow DB > learned.boy`. The caller explicitly saves the library. Normal builds write no experience to global directories.

`goodboy discover OUTPUT.boy PLAN` uses an interactive protocol to investigate the hidden state of unknown snapshots. It sends `S` to request a starting point or `A TOKEN INTEGER` to branch from a snapshot. The peer replies with a 32-character handle and the numerator and positive denominator of a fraction in lowest terms. Fields are space-separated. On success the command saves a standalone predictor and a probe plan. Use `goodboy calibrate PLAN N` to initialize N new snapshots over the same protocol. Initialization rows begin with `I`, followed by a handle and two or three rational values. Pass their integer components in order as command-line arguments to the predictor, then supply one new action per line. It prints the updated fractions on each line. The first gives the predicted reading. The command can fail when no model matches, a denominator is zero or a value exceeds an implementation limit.

`goodboy dream` reads verified prefix expressions and their respective sets of 12 example rows. It generates an optional candidate ranking program. Save the output to a file and set `GOODBOY_POLICY` to select it during induction. It is disabled by default because accuracy fell on the first set of previously unseen tasks. All these commands run locally without an external model, Python or a network connection.

### Reusing experience in search

These 0.4.3-dev experiments apply the prefix expressions above to integer problems with two inputs and a finite domain. Learning and search run locally without Python or a model service. Each input line contains three space-separated decimal integers `x y z`. Input coordinates must lie between −28 and 28 and readings between −1,000,000,000 and 1,000,000,000. Use trusted local data files. Stored state depends on the current searcher. Rebuild it from the lessons after upgrading the experimental version.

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

## Interactive example with a bounded number of relevant switches

`examples/instrument.boy` is an ordinary Goodboy program. It assumes eight binary switches, deterministic readings from 0 through 3 and at most four switches affecting a reading. At runtime it receives only measurements and needs neither Python nor a model. Send `?` on its own line. For each decimal setting from 0 through 255, reply with the corresponding reading on one line. The lowest bit represents the first switch. A line beginning with an equals sign ends the round after at most 24 measurements. Send `?` again for another round or close standard input.

- `= 165 2233001100112233` means exactly one function is consistent with all measurements under the assumptions. Compute the bitwise AND of the input and 165. Locate the result among the 16 submasks of 165 in ascending integer order and read the digit at that position. For example, input 164 gives 3. The mask contains enough switches to express the result and may include irrelevant ones.
- `= ?` means the measurement budget ran out with several different functions still consistent with the readings.
- `= !` means no function satisfies the assumptions. Agreement on a finite sample cannot establish that the device itself meets the assumptions. A hidden influence from a fifth switch can invalidate a conditional conclusion.

```sh
make -s -j1 kit
build/goodboy release build/instrument examples/instrument.boy
printf '%s\n' '?' 2 2 1 2 1 1 2 1 3 0 3 3 0 0 3 0 0 2 3 1 1 0 2 3 | build/instrument
```

## Interactive example with unrestricted switch dependencies

[examples/inquire.boy](examples/inquire.boy) is another ordinary Goodboy program. It handles eight binary switches and four possible noiseless readings that remain stable under repeated measurement. Any combination of switches may affect the result. The program has no device formula and starts afresh on each device.

```sh
make -s -j1 kit
build/goodboy release build/inquire examples/inquire.boy
build/inquire
```

Send a line containing `?`. For each decimal integer from 0 through 255, set the switches according to its bits, with the lowest bit representing the first switch. Reply with `0`, `1`, `2` or `3` on its own line. After readings 24, 48 and 96, the program emits a line of the form `= flag table details`. These reports require no response. Only a line containing a single `.` ends the round. Then close the input or send `?` again.

- The prediction table contains 256 digits in order of setting from 0 through 255. A flag of `1` provisionally accepts the table, and `0` withholds judgment. Either choice can be wrong.
- `project=m` looks up a reading using switch mask m. `xor=d/e` conjectures that applying XOR d to the setting applies XOR e to the reading. `edit=p~q` conjectures that replacing the bits on which p and q differ from their values in p to their values in q preserves the reading for every assignment of the other bits. Multiple rules are comma-separated. Only the first five local substitutions are shown. `rules` counts accepted local substitutions and `free` counts the groups of settings induced by these transformations.
- `min` gives the smallest number of switches that can explain every observed reading. `gap` is the fewest bits needed to specify a partial setting that has never occurred. For example, `gap=6 hide=63/3` means no measured setting satisfies `(x & 63) == 3`. Changing only the readings at these settings preserves agreement with all observations.
- `holes` counts unknown entries before completion from nearby samples. `age` counts how many steps the entire table has stayed unchanged at checks every four steps. `drop` and `last` report the number of internal rule failures and the latest failure. They may reflect temporary guesses made between reports.
- `break=49/64/1/2` means reading 49 first refuted the preceding public prediction table. At setting 64 it predicted 1 but observed 2. `break=-` means no such counterexample has appeared yet.
- With `build/inquire verify`, continue answering the remaining 160 questions after the report at reading 96. In the final `= verified table min=… break=…` report, the minimum number of switches is the device's actual dependency count. Without additional assumptions, the program cannot certify the complete table while any setting remains unmeasured.
