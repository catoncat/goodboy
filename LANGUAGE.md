# Goodboy language reference

The first declaration determines how a source file defines its result. An ordinary program defines functions, records and an entry point. A specification beginning with `early` defines the legal answers for two pieces of input received at different times. A specification beginning with `start` defines a quantity over branching histories. The latter two forms accept separately written [discovery methods](METHODS.md). Each specification is a complete compilation unit.

The compiler resolves names, checks types and evaluation order in ordinary programs, and lowers all three forms to C11.

[Programs](#write-a-program) · [Types](#types-and-control-flow) · [Operators](#operators-and-evaluation-order) · [Input and output](#input-output-and-data-processing) · [Testing assumptions](#testing-assumptions) · [Ranking](#ranking-and-reduction) · [Discovery](#compile-time-implementation-discovery) · [Incremental computation](#aggregates-and-watch) · [Decisions](#decisions-under-uncertainty) · [Planning](#planning-from-rules-and-a-goal) · [Limits](#memory-and-current-limits) · [Command reference](COMMANDS.md)

For a step-by-step introduction, see the [programming guide](GUIDE.md). The [command reference](COMMANDS.md) covers building, running, generating and inspecting programs.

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

An executable has one entry point. Libraries of functions and records can be checked without one. A program with `fn main()` exits with status 0 on normal completion. With `fn main() -> int`, the return value becomes the exit status. Pass one entry file or list several files on the command line. The compiler registers all typed functions and records before checking them, so definitions in different files can refer to one another without forward declarations.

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
build/goodboy run examples/ledger.boy -- 'green tea' 125 3 cake 405 2
build/goodboy run examples/standings.boy -- Moe 9 Rae 17 Cal 9
build/goodboy run examples/numeral.boy -- 2 110101
```

### Source dependencies

An ordinary program can start each file with `use` declarations. For example,
[the ledger](examples/ledger.boy) can load its calculations directly.

```text
use "ledger_lib.boy";
```

Local paths are relative to the file containing the declaration, after
following symbolic links. They must end in `.boy` and cannot contain escapes.
Each resolved path is compiled once. Hard links at distinct paths remain
separate sources because they can refer to different neighbors. Cycles
are valid because files contain declarations and have no initialization
order. Names share one scope. Distinct files defining the same name cause
an error. Only the files needed for the program and their dependencies
need to be present at build time.

`use std.notes;` loads the [notebook library](stdlib/notes.boy) included
with the compiler. An observation records both when a fact took effect
and when it became known.

```text
use std.notes;

fn main() {
    let book = notes_new(1u, 8u);
    let first = book.jot(0u, 0u, 90u, 1u, 1u, 6u, false);
    let revision = book.jot(0u, 0u, 82u, 1u, 3u, 7u, false);
    print(show(book.recall(0u, 0u, 1u, 2u, false).value));
    print(show(book.recall(0u, 0u, 1u, 3u, false).value));
}
```

Both queries concern day one. On day two the price known was 90. By
day three a correction had arrived, changing the answer to 82.
`recall_without` accepts one more argument, the source to remove before
choosing the best remaining record. Hiding source 7 restores 90. See
[dated observations](tests/world/notes/README.md) for ordering and cost.

`use std.mail;` supplies [time-limited messages](stdlib/mail.boy).
`mail_new(n)` reserves one slot per author. A letter waits at a specific
place, addressed to one reader or to everyone (audience `n`). Eligible
readers see a copy once, starting at `ready` and ending just before
`expires`. A reader can take down a message without affecting previous
copies. Unavailable messages return source zero. The caller supplies
unique positive sources, locations, identities and a monotone clock.
See [the theatre dispatch example](tests/world/notes/dispatch.boy).

`use std.splice;` learns how to combine two 16-bit inputs into one.
Each output bit must come from one of the inputs at that position. Supply
`SpliceExample(prior, incoming, wanted)` records to `infer_splice`.
A zero `rule` means no fit. Otherwise `splice(rule, a, b)` executes the
learned operation. When `other` is nonzero the two rules disagree on the
returned `first` and `second` inputs. Add a demonstration on that pair
to distinguish them. Uniqueness is relative to [this family of
programs](stdlib/splice.boy), which includes fixed masks and selectors
reading at most two relative input bits or coordinate bits. For example,
`build/goodboy run examples/estuary/teach.boy -- 0 65534 42` leaves one
coordinate undetermined. The output gives two rules, a distinguishing
input pair and the two predictions. An [independent enumeration](tests/world/splice/check.py)
checks equivalence and witnesses. The [sensor example](tests/world/splice/trays.py)
also includes a task that needs more context than these selectors provide.

`use std.dialogue;` supports joint decisions with private observations.
Give each party its legal actions and define a shared payoff. The library
searches for a protocol using one bit in each direction. The [signals
example](tests/world/dialogue/README.md) emits two standalone Goodboy
programs. Each runs with its own observation and the received bit.

`use std.promise;` brings in [two-party commitments](stdlib/promise.boy).
Keep the return value of each operation. One party proposes a quantity
and two deadlines. The other can counter, agree, refuse or let the offer
expire. Only matching observations from both parties advance the confirmed
quantity. A disagreement retains both observations for review. In the
[archive example](tests/world/promise/archive.boy), two custodians confirm
segments 1 through 4 but disagree on 5 and 6. Only the first four copies
may be retired.

Call `promise_advance` before processing messages at a new time. Deadlines
are inclusive. Each receipt names a party, a fresh increasing ID and the
previous ID. An out-of-turn message, replay or stale reference leaves the
value unchanged. The caller supplies trustworthy identities, an ordered
clock and the authoritative copy of each agreement. An isolated `trial`
can test another response without settling anything. The library does
not authenticate senders or transfer assets.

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

### Values and conversions

- `int` is a signed 64-bit integer. `u32` is an unsigned 32-bit integer. Decimal integer literals default to `int` and take the suffix `u` for `u32`. Write conversions explicitly as `int(x)` or `u32(x)`. Conversion to unsigned preserves the low 32 bits. Addition, subtraction and multiplication wrap at the type width. Integer division truncates toward zero, and division of the minimum signed value by −1 wraps. Division by zero terminates the program. Both operands of a shift must be `u32`, and the shift count must be below 32.
- `f64` is double precision. Decimal literals such as `0.125` and `42.0` require digits on both sides of the point. Exponent suffixes are currently unsupported. Operations include addition, subtraction, multiplication, division, negation, comparisons, `abs`, `sqrt` and `acos`. Use `f64(n)` to convert an integer. Floating-point to integer conversion checks the range before truncation. The input must be finite and in [0, 2³²) for `u32` or [−2⁶³, 2⁶³) for `int`.
- `bool` takes the values `true` and `false`. Conditions require a Boolean. Logical operators take Boolean operands and return a Boolean result.
- `str` is an immutable byte string supporting `+`, `==` and `!=`. Indexing yields a `u32` byte value. Double-quoted literals allow UTF-8 and escapes for backslash, quote, newline, carriage return, tab and the zero byte. Lengths and slices count bytes.
- `struct` defines a record. Pass values in field declaration order to construct one. Assignment copies records by value. Direct recursion that would require an infinitely large record is rejected. Indirect recursion through arrays is allowed.
- `new T[n]` allocates a fixed-length, zero-initialized array of type `[T]`. Lengths and indices are `u32`. Copies share the elements. All accesses are bounds checked, including through parameters, records and aliases. An out-of-bounds access terminates the program. Use `new [int][n]` for an array of arrays.

### Bindings and control flow

- `let x = ...;` fixes a binding. `var x: int = ...;` permits reassignment. Both require initialization. Type annotations are optional. A fixed array binding still permits element writes. Function parameters are local copies that can be reassigned. Blocks introduce scopes, and inner names can shadow outer names. Identifiers contain ASCII letters, digits and underscores, cannot start with a digit and are limited to 95 bytes.
- `if`, `else if`, `else` and `while` use braces. `each i in n` evaluates its upper bound once. The read-only `u32` index `i` starts at zero and stays below the bound. The language supports `break`, `continue`, recursion and `return`. For a function with a return value, the compiler must establish that all paths return. A loop may need an explicit return after it. Line comments use `//` and block comments use `/* … */`.

### Operators and evaluation order

Operands of a binary operator must have the same type. Converting one operand changes the type of the operation. The first subtraction below wraps in `u32` before conversion. The second uses signed operands. The program prints `4294967295` and `-1`.

```text
fn main() {
    print(show(int(1u - 2u)));
    print(show(int(1u) - int(2u)));
}
```

The table runs from highest to lowest precedence. Binary operators at the same level group from left to right. Parentheses override grouping.

| Operators | Meaning | Operands |
| --- | --- | --- |
| `a[i]` `a.field` `f(x)` | Index, field selection, call | Array or string, record, function |
| `!` `~` `-` | Logical negation, bitwise complement, arithmetic negation | Boolean, integer, number respectively |
| `*` `/` `%` | Product, quotient, remainder | Numbers, with remainder restricted to integers |
| `+` `-` | Sum and difference | Numbers. Two strings also support concatenation with `+`. |
| `<<` `>>` | Left and right shifts | `u32` |
| `<` `<=` `>` `>=` | Ordering | Numbers |
| `==` `!=` | Equality and inequality | Numbers, Booleans and strings |
| `&` | Bitwise AND | Integers |
| `^` | Bitwise exclusive OR | Integers |
| `\|` | Bitwise OR | Integers |
| `&&` | Logical AND | Booleans |
| `\|\|` | Logical OR | Booleans |

Arguments and operands evaluate from left to right. The right operand of `&&` runs only if the left is true. The right operand of `||` runs only if the left is false. For example, `i < len(rows) && rows[i].quantity > 0` skips the access when the index is out of bounds. Assignment determines the destination before evaluating the right-hand side.

### Method calls and buffers

A call such as `show(x)` resolves a program declaration first. Use `::show(x)` to select the standard operation explicitly, even if a program declares its own `show`. This lets a method define its own formatting helpers without changing how the compiler reads and writes proposals.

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
| `cpu_us()` | Process CPU time as an `int` in microseconds. Subtract readings around a batch. Resolution depends on the host. An unavailable clock is a runtime error. Excluded from plan rules. |
| `read_line()`, `eof()` | Strip LF or CRLF and preserve embedded zero bytes. The last line can omit the newline. `eof()` becomes true only when a read obtains no line. |
| `print(s)`, `write(s)` | Write a string. `print` appends a newline and flushes. |
| `len(x)`, `slice(s, a, b)` | Byte count of a string or length of an array. A slice covers the half-open interval `[a, b)`. |
| `parse(s)`, `show(n)` | Strictly parse a signed 64-bit decimal integer, or format an integer or double. Floating-point output uses up to 17 significant digits. |
| `s[i]`, `chr(n)` | Read a byte, or construct a one-byte string from a value in 0 through 255. Zero is valid. |
| `buffer(n)`, `contents(b)` | Reserve initial capacity in a growable buffer, or take an immutable snapshot of the current prefix. |
| `trailing_zeros(x: u32) -> u32` | Count consecutive zero bits starting at the least significant bit. `trailing_zeros(0u)` returns 32. |
| `append_byte`, `append_text`, `append_number` | Append a byte, string or decimal `u32` to the first argument, a `Buffer`. |
| `temp_file()`, `file_write(f, s)`, `file_rewind(f)` | Open a temporary file, write a byte string or rewind for reading. |
| `file_read_line(f)`, `file_eof(f)`, `file_close(f)` | Read a line, check for end of file or close the file. All aliases share the open state. |

The checked standard library also provides [matrices and grids](compiler/bind_numbers.h), [sets and queues](compiler/bind_data.h), [JSON and text](compiler/bind_text.h), and [codecs, big integers, dates and files](compiler/bind_library.h). Each `GB_BIND` entry lists the source name, native symbol, return type, memory behavior, argument count and argument types in that order. `GB_ARRAY(TY_U32)` denotes `[u32]`. Assigning a handle shares the underlying object. Using an uninitialized or closed handle raises a runtime error.

For the implementation, start with [goodboy.h](stdlib/goodboy.h), the [runtime interfaces](stdlib/api.h) and the [sorting interface](runtime/order.h).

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

## Testing assumptions

Use `snapshot` to copy state, `trial` to run an isolated call, `shrink` to reduce a failure, `std.screen` to test candidates against counterexamples and `distinguish` to derive the memory needed for future observations.

### Independent state

Array assignment shares storage. `snapshot(value)` evaluates its argument once and returns the same type. It copies all reachable arrays, including arrays inside records. References to the same array in the original still refer to one array in the copy. Cycles are preserved. Numbers, booleans and immutable strings keep their values. The compiler rejects opaque resources such as buffers and files anywhere in the type. A snapshot covers the supplied value only. It cannot reverse external effects.

```text
struct State { stock: [int], display: [int] }
fn main() {
    let counts = new int[1u];
    let today = State(counts, counts);
    let trial = snapshot(today);
    trial.stock[0u] = 7;
    print(show(trial.display[0u]));  // 7
    print(show(today.display[0u]));  // 0
}
```

### Isolated calls

Use `trial` when many experiments share a starting point but only the
observations need to survive. This prints `7` and then `0`.

```text
fn spend(a: [u32], b: [u32]) -> u32 {
    a[0u] = a[0u] + 7u;
    return b[0u];
}
fn main() {
    let stock = new u32[1u];
    let cost = trial spend(stock, stock);
    print(show(cost));
    print(show(stock[0u]));
}
```

The function must be an ordinary named `fn` with a return value.
Arguments run once in the caller, from left to right. After the last
argument, the callee gets one private copy of the entire argument graph.
Aliases across arguments and cycles within the graph are preserved.
On return, the caller receives an independent copy of the result,
including reachable arrays and text slices. The runtime closes any
remaining local temporary files and discards the working storage of the
call. Trials can nest. Opaque resources cannot cross either boundary.

Input, output, errors and the cost of execution are real. A read consumes
a line. A panic still terminates the process. Arguments can change the
caller before copying begins. Use [the reservation](tests/discovery/trial/reservation.boy)
to check the order, or [the swatches](tests/discovery/trial/swatches.boy)
to retain a few bytes from each large intermediate.

### Reducing a counterexample

Suppose a program eliminates the candidate with the fewest first choices. Could that person still beat each other candidate in a head-to-head vote? In [ballots](examples/ballots.boy) the predicate `upset` detects this failure. The language controls the experiments.

```text
shrink minimal, found by sample in n {
    yield upset(ballots, sample);
}
```

The bound `n` is a `u32` evaluated once. Each trial receives a fresh ordered array of original indices. The first trial contains all indices. If the predicate returns false, the result is `found == false` and an empty array. Otherwise the reducer tries to omit contiguous chunks of the survivors from left to right, starting at half the length rounded up. Success restarts the scan and caps the width at half the new length rounded up. An unsuccessful pass halves the width, rounding down. The last pass tries single deletions. Empty inputs are valid.

With a stable predicate, a true result guarantees the returned subset still fails and no single deletion preserves the failure. Smaller failures may exist. The number of trials can be quadratic. The block ends with a Boolean `yield`. It runs ordinary code and can have side effects. Use a fresh snapshot in each trial if the experiment mutates shared state.

```sh
build/goodboy run examples/ballots.boy -- ABC BAC BAC CAB CAB
```

A has one first choice but beats both B and C by three votes to two. An independent recount checks every single deletion.

### Which differences can matter later?

Two positions on a dial may show the same light today. A future button press can reveal which position the dial was in. Give `distinguish` the current readout at every position and the effect of each button. It derives the smallest set of states that preserves the readout after **every** finite sequence of presses, including no presses.

```text
fn main() {
    let light = new u32[12u];
    each s in 12u { if s % 4u == 3u { light[s] = 1u; } }
    distinguish id, first, move from light by s, button in 2u {
        yield (s + 1u + button) % 12u;
    }
    print(show(len(first)));               // 4 states
    print(show(id[11u]));                  // state 3
    print(show(move[2u * id[11u] + 1u])); // state 1
}
```

The readout is a `[u32]`. The number of actions is a `u32`. The two expressions run once, left to right. The runtime copies the readout elements after both evaluations. The block then runs once for each pair in state order, with the action varying fastest. Both indices are read-only. Yield the successor's original index as a `u32`. An out-of-range successor or a table with more than 2³²−1 entries stops the program.

All three results are `[u32]` arrays. `id[s]` names the class of state `s`. Classes are numbered from zero in order of first occurrence. `first[g]` is the least original index in class `g`. With `k` actions, `move[g*k+a]` gives the next class. This table works from every member of the class. Zero actions group states by the current readout alone. An empty state set gives three empty arrays.

The runtime repeatedly separates states whose readouts or successor classes differ. Once no class splits, the result holds for arbitrarily long inputs. The guarantee applies to the captured table. Include all relevant state in the input when modeling an external process. The [tests](tests/discovery/algebra/classes.boy) independently search for distinguishing sequences.

### Searching with counterexamples

A single failed check rules out a candidate. The `std.screen` module lets the caller choose which failures to try first. Here the last requirement rules out every capacity below 27.

```text
use std.screen;

fn main() {
    let required = new u32[100u];
    required[99u] = 27u;
    let s = screen(32u, len(required));
    var trials = 0u;
    while screening(s) {
        trials = trials + 1u;
        reply(s, candidate(s) >= required[question(s)]);
    }
    if survived(s) { print(show(candidate(s)) + " in " + show(trials)); }
}
```

The result is `27 in 226`. Starting from the first requirement each time would take 2,800 checks. `screen(n, m)` starts at row zero. For each row below `n`, answer the current `question(s)` until a test fails or all `m` pass. At the end, `candidate(s)` gives the first survivor, or `n` if there is none. With zero tests, any row passes. Zero rows always means no survivor.

`reply` tries distinct failing questions first in order of discovery. To change their priority, use `reply_at(s, ok, rank_at)` with a `u32` rank. A failure moves to the requested rank, capped at its current position and at the end of the previous witness list. Rank zero gives the most recent failure priority. A pass never changes the order. The first `witnesses(s)` entries of `s.order` together rule out every rejected row.

The module uses one mutable permutation of `m` indices. Aliases share both the cursor and the permutation. Use `snapshot` for an independent branch. Treat all fields as read-only and call `question` and `reply` only while `screening(s)` is true. Moving a failing question can shift up to `m - 1` indices. Reordering preserves the answer when each check has a stable result. Effects, including the order of observations, can vary. See the [implementation](stdlib/screen.boy) and [exhaustive tests](tests/discovery/invention/priorities.boy).

## Ranking and reduction

[Median](examples/median.boy) reads any positive number of unsigned observations and prints the lower median. For example, `build/goodboy run examples/median.boy -- 19 200 21 5` prints `19`. A function can also keep the order local to a calculation.

```text
fn sample(x: u32, n: u32) -> u32 {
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

`bill` is a read-only binding scoped to its block. `let saved = bill;` stores an ordinary number. Subsequent appends leave it unchanged, and `undo saved;` cannot operate on the original history. Producers in `rank`, `fold`, `bytes`, `shrink` and `distinguish` cannot declare or update a `watch`.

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

## Worlds, intents and beliefs

A `world` gives changes a history. An `intent` describes an operation that can wait, yield to another operation, and resume. A `belief` makes a fallible prediction from observations. All three are ordinary source declarations. The compiler checks who can see a field and translates rules into typed Goodboy functions. There is one world schema and at most one shared belief per program. A program may instantiate the schema many times.

```text
world Lab(8u) {
    shared band = self % 2u;
    signal clear;
    private reply;
    shared exposure;
}
belief Sky for clear keep 32u { band[target] }

intent Observe {
    when phase == 0u {
        probe Sky into reply[self] resume 1u after 1u;
    }
    when reply[self] == 2u {
        exposure[target] = exposure[target] + 1u;
        finish;
    }
    when true { cancel; }
}
fn main() {
    let a = Lab(40u, 64u, 8u);
    let t = turn_begin(turn_new(a.world, 1u), 0u, 0u);
    turn_write(t, clear(4u), 2u);
    if turn_commit(t, 0u) != 0u { panic("setup"); }
    let id = Observe(a, 1u, 4u, 5u, 2u);
    let first = advance(a, 1u);
    let second = advance(a, 2u);
    print(show(intent_status(a, id)));             // 1
    print(show(world_now(a.world, exposure(4u)))); // 1
}
```

### State and effects

`Lab(40u, 64u, 8u)` creates an `Agenda` with space for 40 committed revisions, 64 changed cells and eight manually submitted goals. The constructor reserves additional space for initializers and standing intents. A field is a column of `u32` cells indexed from zero. It defaults to zero. Initializers may use scalar operations on literals and the row index `self`. A schema admits 1–64 fields and 1–16,777,216 rows, subject to available memory.

| Field | Effect allowed inside an intent |
| --- | --- |
| `shared` | Read and write at `self`, `target` or an in-range literal row |
| `private` | Read and write at `self` only |
| `ledger` | Read as shared. Only balanced steps can transfer units. The compiler checks each ledger separately. |
| `edge` | Read or write a directed pair such as `orders[self,target]`. All pairs start at zero. |
| `signal` | Sample the target through a probe. Zero means no reply, 1 means no and 2 means yes |

Each edge column reserves a logical square of row pairs in the sparse world store. The entire schema must fit in 2,147,483,647 logical cells. The host can use a two-argument locator such as `orders(i,j)`. Ledger balance is enforced on intent code. The host remains responsible for its own direct edits.

Rules may use scalar arithmetic, comparisons, Boolean operations, fields and the `u32` values `self`, `target`, `phase` and `tick`. Calls to arbitrary functions and external I/O are excluded. Each intent tries its guards in order. Failed guards contribute the reads they performed. Short-circuited expressions make no reads. Writes are staged in source order and subsequent expressions see them. The trusted host can inspect and initialize any column using its generated cell locator, such as `clear(4u)`. These restrictions on rules provide no sandbox for host code.

### Time and contention

`Observe(a, actor, target, priority, deadline)` returns a nonzero handle on success and zero on invalid IDs or exhausted slots. Deadlines are inclusive. Zero disables the deadline. The first phase is zero. A rule ends with `finish;`, `cancel;`, `resume 2u after 3u;` or `again;` (phase zero one tick later). A cancellation can commit cleanup writes. Phases and delays are literals. Delays must be positive.

`advance(a, tick)` visits pending intents by descending priority, oldest first on ties by default. A sleeping intent or one without a matching guard yields to another intent of the same actor. At most one proposal per actor proceeds. All proposals use the same entry revision and predictions. Validation then runs in that order on a single thread. A change to any cell read or written by an earlier proposal invalidates a later proposal that relied on its old stamp. Even a value restored to its old value has a new stamp. Disjoint writes can both commit. This is a check of the current proposals. Future proposals can have different dependencies.

Only a successful commit advances a phase or teaches a lesson. A rejected proposal remains pending for a later tick. The return value counts commits. Inspect `agenda_stats(a)` for conflicts, full storage, expiration, lessons and errors. Duplicate or decreasing ticks set error 1. The scheduler visits only the tick supplied. It does not fill gaps. A full store can reject part of a batch. Each accepted proposal is atomic. No fairness guarantee prevents starvation by a higher priority.

`intent_status(a, id)` returns 0 pending, 1 finished, 2 cancelled, 3 expired or 4 invalid. Query `intent_phase`, `intent_conflicts` and `intent_cell` with the same arguments. `forget(a, id)` releases a terminal slot and invalidates its handle.

`rotate_turns(a, offset)` immediately rotates each equal-priority group to the left by `offset % size` positions in its current order. The offset is a `u32`. Sleeping intents and pending expirations still count. Only queue links change. A new tie still goes last in its group. Rotation takes linear time in pending intents and constant extra space.

With fixed membership, calling `rotate_turns(a, 1u)` between ticks puts each tied intent first once per cycle. Multiple intents from one actor can change relative order. Higher priorities, conflicts and differing numbers of intents can still affect who acts. [Three radios](tests/world/rotation.boy) demonstrate both changed winners and a change in total throughput.

### Repeated interactions

`intent Share for each near 3u priority 2u` starts one intent per row. Omitting `near` targets the row itself. A neighborhood is a ring with a radius from one through half the population. Phase zero tries distinct neighbors in rotating order and takes the first with an enabled rule. Eligibility is required only for the chosen partner. Rejected candidates contribute no reads to the transaction. A nonzero phase keeps the partner. Returning to phase zero reopens the search. A probe inside a neighborhood intent must resume at a nonzero phase to keep the reply paired with its source. The [kiln example](examples/kilns.boy) uses three guarded rules for reservation, completion and shift changes.

### Choosing a sequence of steps

An intent can give a set of legal exchanges and outcomes to `seek`. In this example the cook starts with money and a neighbor has flour. No rule tells the cook to buy flour before baking.

```text
world Cove(2u) {
    ledger coin = 1u - self;
    shared flour = self;
    private cake;
    private meals;
    edge orders;
}
intent Cook for each near 1u priority 1u {
    seek 3u limit 40u {
        Buy: coin + target.flour -> target.coin + flour + orders;
        Bake: flour -> cake;
        Eat: cake -> meals worth 10u;
    }
}
fn main() {
    let a = Cove(12u, 24u, 0u);
    let n = advance(a, 1u);
    let s = a.turns[0u].work[0u].search;
    print(step_name(s.first) + " " + step_name(s.goal)); // Buy Eat
    print(show(world_now(a.world, orders(0u, 1u))));     // 1
    print(show(world_now(a.world, meals(0u))));          // 0
}
```

Each step has a name, an optional `when` condition, an optional `cost` expression, inputs, outputs and an optional terminal `worth`. Write `Press when ready[self] > 0u cost rate[target]: 2u ore -> target.part worth 7u;` to charge a variable search cost. An empty side is allowed. At least one term must appear. The transaction takes the inputs in order, then adds the outputs in order. Missing stock or an overflowing addition rejects the entire attempt. Coefficients and rewards are positive `u32` literals. A term defaults to one unit.

A bare name refers to the actor and `target.field` to a neighbor. For a directed edge the two forms refer to opposite directions. A step involving a partner requires `near`. Every such step may choose a different neighbor. By default the author gives standing permission for these exchanges. Guards and costs see the projected state just before the step. They can use the current tick and visible fields. Probes and predictions are excluded. The tick stays fixed and phase is zero throughout the projection.

For a partner veto, put named grants before the steps of a single `seek` block.

```goodboy
seek 1u limit 2u {
    grant Copy: exportable[self] == 1u && credit[target] > 0u;
    Copy: credit + target.quota -> target.credit + copies worth 8u;
}
```

In a grant, `self` is the prospective partner and `target` is the proposer.
The partner may test its own private fields. Both indices of a directed
edge use this perspective. Literal indices stay fixed. The Boolean expression
runs after the proposer's guard and before cost or transfers, on the same
projected state. A refusal spends the candidate trial and discards the attempt.
Replaying the chosen first step validates its actual reads and writes,
including the cells read by its grant. A retry asks again.

Once a block declares any grant, each partner step in that block needs exactly
one. Use `grant Name: true;` for unconditional permission. Local steps take
no grant. A grant uses no step slot or cause number. Each era has its own
declarations. Other blocks, ordinary intents and host edits retain their
existing permissions. The [archive example](tests/world/consent/archive.boy)
checks revocation and an atomic exchange.

A plan ends at the first step with a reward. The [planner](stdlib/seek.boy) tries increasing lengths and maximizes reward divided by total cost. Ties favor shorter plans, then depth-first source and neighborhood order. Each step costs one unless specified. A zero cost or total above 2,147,483,647 makes the path ineligible. Costs rank alternatives. They neither transfer goods nor advance time. The compiler traces field dependencies back from terminal steps to skip intermediates too far from any outcome.

Only the first step is submitted. The transaction validates just that step's reads and writes. Future steps reserve nothing. Search starts over on the next tick. `advance` defers stale proposals. Calling `settle(a, tick)` instead gives a stale search one new attempt against the latest state in the same tick, in the original priority order. The clock defers a revised intermediate step if every cell it would write was touched since tick entry and would return to its entry value. This prevents a pair of borrowers immediately taking the same tool back from each other. Terminal steps are exempt. The check gives no general progress guarantee. Ordinary guarded intents keep their existing behavior. An unsuccessful retry still counts as a conflict. If the new plan fails for lack of log space, both `conflicts` and `full` increase and the intent keeps the original conflicting cell.

Each invocation admits 1–64 steps, depth 1–8 and a limit of 1–1,000,000 candidate extensions. Each extension may replay its entire prefix. Replaying a chosen first step is extra. Reaching a limit can leave a better plan unseen. The last attempt for an actor records `first`, `partner`, `goal`, `reward`, `cost`, `steps`, `tried`, `clipped` and `revised` in its search trace. Zero steps means no plan was found. A retry combines work and clipping across its two attempts. Several intents can try in one tick. For totals across all searches use `agenda_stats(a).extensions`, `.clipped` and `.retries`. Use the revision log to identify what committed.

### Changing the search rules at a tick boundary

A guarded step can still spend a trial when its guard fails. Adding a new
option this way can silently change decisions made before its introduction.
To keep it out of earlier searches, select the entire rule set first.

```goodboy
intent Label for each priority 1u {
    before 6u {
        seek 2u limit 4u {
            Cut: -> blank;
            Print: blank -> labels worth 5u;
        }
    }
    seek 1u limit 2u {
        Finish: blank -> 3u labels worth 9u;
    }
}
```

At tick 6 a blank left at tick 5 is still available. Only the final search
can use it now. Each boundary is a positive, strictly increasing `u32`
literal. The first boundary greater than the current tick wins. A final
unconditional `seek` is required. Each block owns its steps, depth, trial
limit and ranking. The agenda, ring and world state persist across blocks.
The barrier analysis conservatively includes all blocks regardless of time.

For replay across builds, keep checking `world_receipt`. Adding steps can
renumber later intents' recorded causes even when their actions are the
same. The [prefix check](tests/world/eras/check.sh) includes a clipped case
where guarding an inactive option changes the first tick.

### Asking which cells must stay empty

A host can inspect the consequences of its declared intents before any actor
moves. For example, a label needs two print runs. If every producer of ink
requires a live neighbor, an isolated station cannot earn a label, regardless
of search time. The [press example](tests/world/barriers/closed.boy) also
checks a cycle that cannot supply its own first unit.

```goodboy
let b = widening(a, 3u);
if stays_zero(b, score(2u)) {
    let reasons = barrier_cuts(b, score(2u));
    each k in len(reasons) { print(step_name(reasons[k].rule)); }
}
```

* `barriers(a)` examines the current snapshot. A true `stays_zero(b, cell)`
  guarantees zero now and after any number of commits by these intents.
  False leaves the question open. A host edit, a rule change or a different
  snapshot requires a fresh query. The answer is never used to restrict moves.
* `widening(a, k)` also considers adding up to `k` more rows on each side to
  every existing neighborhood, capped by the ring. Pass at most half the row
  count. `barrier_gap(b, cell)` is a lower bound on the extra radius needed
  for a positive value. A result of `k + 1` rules it out throughout the sweep.
  The first unexcluded radius can still fail in execution.
* For a proven zero, `barrier_cuts(b, cell)` lists one failed premise for
  each declared producer and partner in the original neighborhood. Read
  `rule`, `actor`, `target`, `cell` and the required inclusive `low..high`.
  A cell with no producer gives an empty list. Explanations can be cyclic.
  When `cell == b.map.cells`, the premise is a resource pool. Inspect
  `pool.needed`, `pool.available` and `pool.weights`, indexed
  by `b.map.fields`. The fields expose their name, base cell and size.

The compiler extracts inputs, outputs, directed addresses and simple field
comparisons with unsigned literals in conjunctions, including grants from the
partner's perspective. The [analysis](stdlib/barrier.boy)
starts each cell at its exact value. A possible consumption opens its lower
bound to zero. A possible production opens its upper bound to the maximum.
Each step requires all its inputs, so it takes the largest radius bound among
them and its partner. Competing producers take the smallest. Iterate until
nothing changes. Every real first step is included, so induction covers
later steps even when their choices differ. Unrecognized guards, timing,
costs, scheduling and search limits impose no restrictions in this analysis.
Any column written by an ordinary guarded intent is open in both directions.
A second check looks for resource pools. Start with the columns consumed
together. Whenever an exchange could grow their total, add its input
columns and try again. If a rule can still increase the sum, raise the
weight of a column it depletes just enough to pay for the excess. The
search allows 256 such corrections per pool and weights up to 4,096.
If those weights give a bound too loose to use, try the common increment
of each active column as one unit. The alternative proposal uses a common
denominator that must fit in a `u32`. A lower guard bound and consumption
of the same column can overlap. Charge only their maximum. Check every
candidate against the original quantities in every exchange and exclude
arbitrary assignments to the pool. A step that needs more than the entire
opening pool cannot run. This heuristic can miss useful
pools and cannot account for every correlation. Use
`barrier_analyze(a, k, false)` to measure individual cells alone or
`barrier_analyze(a, k, true)` for pools with unit weights. The ordinary
`barriers` and `widening` queries include repricing.

The host pays for dense arrays over the logical cells, including edge squares,
and repeated passes over the candidate interactions only when it asks.

### Refining an open question

`refine_zero(b, cell, limit)` asks about the original neighborhood. Use the
result of `barriers(a)` or `widening(a, k)` as `b`. The returned
`BarrierRefinement` has a Boolean `proved`. A proof covers all future
commits under the same assumptions as `stays_zero`. A false answer leaves
the question open. The query never changes the world.

The query first accepts an existing proof (`reason == "prior"`). Otherwise
it starts by recording only the sum of all cell values. A step must be
able to pay for its inputs from these totals. A lower guard bound applies
to a group sum and an upper bound applies only to a singleton. If this
coarse model could produce the requested cell, replay that path with each
address separate. The first failed requirement selects an address to
split out. Repeat until a finite closed set rules out all such paths
(`"closed"`), a path survives the relaxation (`"unknown"`) or capacity
runs out (`"limit"`). A surviving path may ignore scheduling or guards.
After a proof, try merging groups again, keeping only verified mergers.

Read `splits[0..count)` for the sequence of conflicting cells, causes,
actors and targets. For a closed proof, `group[c]` gives each address's
final group, `groups` the number of groups and `states` the number of
reachable group vectors. The query tries at most `limit` projected step
instances, including merger attempts, and reports this count in `trials`.
Replay and duplicate detection cost extra. Each pass stores at most
256 states. Ordinary assignments to fields disable refinement.

For worlds larger than 64 logical cells the query first works backwards
from the goal. For every step that could change a selected address, add
its inputs and recognized guard addresses. Include takes as well as
outputs, both edge directions as declared and every rule era. Ignore a
step only if the original bounds already exclude it or it cannot change
the selected cells. Outputs outside the final set impose no constraints.
This preserves every real transition on that set, possibly adding others.

A separate discovery pass allows 131,072 rule instance visits, counted
in `scanned`. The resulting problem must fit in 64 selected addresses,
512 grounded steps and 4,096 terms. Exceeding any bound leaves the
answer open. In a closed proof, `group[c] == groups` means the query
dropped address `c` from its representation. Split records retain
original addresses and actors. The initial analysis and the address
index still use space proportional to the full logical address count.
See [the checked examples](tests/world/barriers/transfer/README.md).

### Evidence and revision

A belief projects one through 32 public expressions onto a categorical predictor. It keeps a bounded window of 1–4,096 verified labels. Referencing its name yields 0 for abstention, 1 for a negative prediction or 2 for a positive prediction. It evaluates the features lazily on the entry state, even if a previous assignment staged new values. The rule author decides when to seek evidence. A probe occupies the entire action, writes the reply to a private field and resumes after an explicit delay. A zero reply teaches nothing. A positive prediction alone never certifies a fact.

The [learner](stdlib/belief.boy) fits a constant, one feature or a pair. It rewards repeat observations and penalizes disagreements and extra columns. Tied candidates must agree. Unsupported or ambiguous cases can abstain. Three wrong predictions within six labeled updates can shorten the window to the suffix starting at the oldest of the three errors. The model then refits. Error accounting uses the actual proposal-time prediction. The learner cannot detect an unobserved change. Check `belief_feature`, `belief_arity`, `belief_changes`, `belief_errors`, `belief_resets` and `belief_witness_guess` on the agenda's `mind`.

### History and lifetime

`world_head(w)` returns the current revision. Read a value with `world_at(w, revision, cell)`. Inspect a revision with `world_actor`, `world_tick`, `world_cause`, `world_previous` and `world_write_count`. The cause is a source-order rule number. Use `--explain` for its location. Cause zero is reserved by convention for host changes. The [store](stdlib/world.boy) copies one tree path per distinct written cell and shares the remaining paths. Reads take at most 32 tree steps.

`world_fork(w, revision)` creates a separate head sharing history and storage budgets. It forks field values only. Use `snapshot(a)` for an independent copy including the queue and beliefs. `world_close(branch)` releases the history pin. `world_prune(w)` on the owner returns false while any branch remains pinned. On success it compacts live values in place, advances the revision floor and retires **all** prior revisions and outstanding turns. Check `world_retained(w, revision)` before reading old handles. Pruning cannot recover discarded history if a future rule requires it. `world_checkpoint` instead allocates a fresh store with the copied values and a new revision namespace.

For host changes, reuse a `turn_new(w, capacity)` scratch area. Begin each attempt with `turn_begin`. This invalidates previous uses of the same scratch area. Give overlapping attempts separate storage. `turn_commit` returns 0 on success, 1 on stale or superseded work and 2 on exhausted capacity. Rejected writes never become visible. Recycle goal slots explicitly. A full world log is never silently truncated.

### Comparing two builds at a tick boundary

A world declaration provides `world_receipt(a) -> str`. A trusted host can pause between ticks and compare this string with the result of replaying the same inputs in a new build. Keep the old build available until the comparison succeeds. Replay must suppress external effects such as sending messages or charging a customer.

The receipt includes the world and belief declaration tokens, intent headers in order, the complete retained write log and revision metadata, the goal queue with wake times, the last tick statistics, and the predictor's live evidence and rules. It includes private data. Keep it inside the trusted host. The store must be an unpruned owner with no open branches. Cost grows with the journal, goal slots and retained observations.

Rule bodies can change. Equality only establishes that these two runs reached the same recorded state. It cannot certify what a phase means under new rules, reconstruct lost inputs, or check arbitrary host memory and external effects. The [two-build test](tests/world/replay/check.sh) runs the second program from the beginning and gives it new inputs only after the check. It requires no native memory transfer.

Run `make world-test` for the language checks and independent judges. Run `sh tests/world/native.sh` for the subset without Python.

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

Ordinary programs allocate from a process-local arena. Where the compiler proves temporary data cannot survive into the next iteration, it reuses storage in a loop, including temporary lines allocated by helper functions. In particular, when a loop starts with only numeric or Boolean bindings, a trial may pass local arrays and records through arbitrary functions and discard that storage on the next iteration. Live watches are excluded because they can own hidden logs. The compiler retains storage when a call may save a reference through an outer array or record, or write a string, array or record outside the local scope. Early returns preserve valid results. There is no tracing garbage collector. Long-lived data and loops where reuse cannot be proven safe may continue to consume memory. Reclaiming a region automatically closes its temporary files. Call `file_close` explicitly for long-lived files.

The same lifetime rule applies to trials in `shrink` blocks.

The compiler propagates allocation information through the call graph. Mutually recursive functions with no path to an allocation need no arena checkpoints. A buffer created with a fixed binding inside a loop can be reclaimed at the end of the iteration. If a reference is assigned to an outer variable or passed to a function that might retain it, the compiler preserves the storage.

Ordinary type checking needs no C compiler. An explicit `--method` request builds and runs its method even during `check`. Native code generation still uses a C backend. Source imports share a global scope. There are no user-defined generics, private module namespaces or package manager. The compiler allows up to 1 MiB per source file, 1024 top-level definitions and 64 parameters per function. Expression and block nesting are also bounded. Compilation provides no isolation for untrusted code.
