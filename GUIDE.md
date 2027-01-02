# Programming in Goodboy

This guide builds a command-line program, splits it across files and shows three ways to give the compiler more freedom over implementation. Run the commands from the source directory.

## Build the toolchain

Use a POSIX shell, Make and a C11 compiler with 128-bit integer support. Set `CC` to select the compiler, for example `make CC=clang`. The symbolic front end and the test suite also use Python 3.11 or later.

```sh
make
```

Keep the contents of `build/` together. The driver uses the compiler, support programs, headers and libraries next to it. Executables produced by the standard host toolchain can run separately.

## Specify a result

In [rotations](examples/rotations.boy) one person knows the previous shift and another learns an offset. They need to make a legal assignment. The compiler searches for a short message between the two people.

```sh
build/goodboy check --explain examples/rotations.boy
printf '0 0\n2 1\n' | build/goodboy run examples/rotations.boy
```

The check covers all 36 combinations. Each output line contains the message and a legal assignment. [Programming discovery methods](METHODS.md) shows how to change the search and build each half independently.

## Write your first program

Save this program as `hello.boy` in the source directory.

```text
fn main() {
    let name = "Goodboy";
    print("Hello, " + name + "!");
}
```

```sh
build/goodboy check hello.boy
build/goodboy run hello.boy
```

A successful check is silent. The second command compiles a temporary executable, runs it and prints `Hello, Goodboy!`. A program starts in `main`. The compiler infers the type of `name` from the string literal. A `let` binding keeps the same value. Use `var` for a binding you intend to reassign.

Replace the body of `main` to read lines until the end of the input stream.

```text
fn main() {
    while true {
        let line = read_line();
        if eof() { break; }
        print(show(len(line)) + " bytes");
    }
}
```

```sh
build/goodboy release build/line-size hello.boy
printf 'dog\n\n' | build/line-size
```

The output is `3 bytes` followed by `0 bytes`. A blank line is valid input. Checking `eof()` after the read distinguishes it from the end of the stream. Strings store bytes, so `len` counts bytes.

## Work with records and arrays

A ledger records a price in cents and a signed quantity. A return has a negative quantity. The calculation belongs in [ledger_lib.boy](examples/ledger_lib.boy).

```text
struct Row { name: str, price: int, quantity: int }

fn cost(row: Row) -> int {
    return row.price * row.quantity;
}

fn total(rows: [Row]) -> int {
    var amount = 0;
    each i in len(rows) {
        amount = amount + cost(rows[i]);
    }
    return amount;
}
```

`[Row]` denotes an array. The loop visits each valid index, starting at zero. Passing a row copies its fields. Passing the array shares its storage. A function can change elements of a shared array even when the binding is immutable.

[ledger.boy](examples/ledger.boy) reads arguments in triples, builds the array and formats the amounts. Its first line, `use "ledger_lib.boy";`, loads the calculations relative to the entry file. Put the program arguments after `--`.

```sh
build/goodboy run examples/ledger.boy -- tea 125 3 cake 405 2 tea 125 -1
```

```text
tea x 3 = 3.75
cake x 2 = 8.10
tea x -1 = -1.25
Total = 10.60
```

Try changing the last quantity to `-3`. Both tea entries then cancel and the total is `8.10`. The compiler checks declarations across files before checking bodies. You can list the library first or last.

## Describe a bounded search

In [cartons.boy](examples/cartons.boy), each box holds up to 12 items. The function returns the first count that fits the order.

```text
discover fn cartons(units: u32) -> u32 over (257u) {
    first boxes in 23u { boxes * 12u >= units }
}
```

Both upper bounds are exclusive. `257u` specifies the inputs on which the compiler can install a verified replacement. `23u` limits the original search to 0 through 22 boxes. The suffix `u` denotes an unsigned 32-bit value.

```sh
build/goodboy run --explain examples/cartons.boy
build/goodboy run --discovery=source examples/cartons.boy
```

Both runs print the same four answers. The first also traces a failed guess and the verification of a replacement on all 257 inputs. The second uses the search directly. A replacement must give the same result as the search, even when more than one count fits.

For a compile-time error you can investigate, change `12u` to `10u` in a copy. The compiler finds that 221 items no longer fit. Raising the candidate bound to `27u` makes room for 26 boxes. See [declaration semantics](LANGUAGE.md#declaration-semantics) for the out-of-domain behavior.

## Maintain a result as data changes

For every arriving parcel, charge the sum of the earlier weights times one plus the arriving weight. [parcels.boy](examples/parcels.boy) specifies the total over the whole history.

```text
fn fees(items: [u32]) -> u32 {
    return sum b in items {
        sum a in before b { a * (b + 1u) }
    };
}
```

Inside `main`, the declaration `watch bill = fees with undo;` creates an initially empty history. The example accepts a digit to append a weight, `?` to print the total and `-` to undo the last append. It prints the total once more at the end of the line.

```sh
printf '132?-?1\n' | build/goodboy run --explain examples/parcels.boy
```

| History | What just happened | Total |
| --- | --- | ---: |
| 1, 3, 2 | The second parcel adds 4. The third adds 12. | 16 |
| 1, 3 | Undo removes the third parcel and its charge. | 4 |
| 1, 3, 1 | The replacement adds 8. | 12 |

The compiler derives two running values, the sum of prior weights and the bill. It also logs one word per event to support undo. The sum is necessary even when the current bill is zero. Histories containing only 1 or only 2 both cost zero, but appending 1 produces different bills. The explanation prints this counterexample.

## Choose a question under a budget

The [observatory](examples/observatory.boy) can check the sky, tracking lock, transient signal and calibration lamp. A `decide` declaration lists the cost of each observation and the conditions for each action. The program supplies four readings followed by a time budget. A reading of 0 means unknown, 1 false, 2 true and 3 unavailable.

```sh
printf '0 0 0 3 2\n0 0 0 3 3\n0 0 0 3 6\n' | build/goodboy run examples/observatory.boy
```

The same lamp is unavailable in every row. With two time units the result is `?`, so the caller should stop. With three units it gets `?locked`, because an unlocked telescope may still be aligned after checking the sky. With six units it gets `?clear`. The caller must perform the measurement and supply the new facts and remaining time on the next call.

## Where to go next

- [Language reference](LANGUAGE.md) covers types, evaluation order, memory and limits.
- [Command reference](COMMANDS.md) documents compiler options, generated programs and experimental tools.
- [Correcting historical records](design/EDITS.md) shows how to change or remove earlier events.
- [Planning under uncertainty](design/ACTION.md) builds a controller for a sequence of actions.
- [Learning from prior searches](design/PRACTICE.md) describes optional search memory and its costs.
