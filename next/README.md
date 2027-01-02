# Goodboy language experiment

What must a program remember to answer a question it has yet to hear? Write the requirements once. Try different hypotheses about useful information, get counterexamples and compile the verified result. A hypothesis can fail without changing which answers are acceptable.

This is an independent compiler with a new source language. Build from the repository root with a POSIX shell, Make and Clang or GCC. The tests use Python 3.11 or later.

```sh
make next
gb=build/next/goodboy
$gb check --explain next/examples/rotations.boy
printf '0 0\n2 1\n' | $gb run next/examples/rotations.boy
make next-test
```

## A decision split across two places

In [rotations](examples/rotations.boy) a worker reports their previous shift. Tomorrow a coordinator learns an offset and must choose any day other than the rest day.

```text
early last_shift in 0..11
late offset in 0..2
answer day in 0..2
accept day != (last_shift + offset) % 3
```

The first program sees only `last_shift`. It sends **one of two symbols**. The second sees the symbol and `offset`. It cannot recover the exact rest day, yet it can always choose a working day. At offset zero, shifts 0, 1 and 2 allow {1,2}, {0,2} and {0,1}. Any pair can share a message. All three together cannot. This is why the compiler tests the intersection of *all* acceptable sets within each group.

```sh
$gb build build/next/send --sender next/examples/rotations.boy
$gb build build/next/receive --receiver next/examples/rotations.boy
code=$(echo 2 | build/next/send)
echo "$code 1" | build/next/receive
```

Use fresh output paths. Both halves must be built from the same source and options. The combined program reads one whitespace-separated early and late tuple per line and prints the symbol and answer. `emit` writes standalone C11. Compiled programs contain only the tables they need. The compiler replays every legal pair against the original rules before emission.

### Source rules

Declare one or more `early` integers, optional `late` integers, then one `answer`. Inclusive endpoints are in 0..1000000. Use one declaration per line, ASCII identifiers up to 47 characters and `#` for comments. The current limits are 23 inputs, 128 early tuples, 4,096 late tuples, 65,536 pairs and 64 possible answers.

* `let name = expression` abbreviates a pure expression. Operators are unary `-` and `!`, then `* / %`, `+ -`, comparisons, equality, `&&` and `||` with C precedence. Integers are checked signed 64-bit. Division truncates toward zero. Logical operators short-circuit.
* `given` restricts legal inputs. It cannot depend on the answer. The caller must keep these promises. Executables check individual ranges only. At least one input must be legal.
* Every legal input must admit an answer satisfying all `accept` lines. At least one line is required. See [fare](examples/fare.boy) for a restricted domain.
* `guess cycle(k in 2..5) = last_shift % k` proposes sending a feature of the early inputs. Parameters are optional. Equal values share a symbol. The compiler checks each setting, reports conflicts with `--explain` and can fall back to search. `--using=cycle` requires this particular hypothesis. On rotations it needs three symbols. `--identity` sends twelve, and `--greedy` merges in input order.

The search minimizes symbol count. `--budget=N` limits attempted assignments to groups (default 50,000), excluding preprocessing and verification. When interrupted, a verified solution may have an unknown minimum. With `--limit=N` the compiler must fit the channel. Exit 2 means invalid input, 3 means inconsistency, a refuted requirement or a proven impossible limit, and 4 means inconclusive. A failed search never proves impossibility.

## Carry a conjecture into another program

```sh
$gb derive --explain next/examples/fare.boy > build/next/idea.boy
cat build/next/idea.boy
$gb check --explain --ideas=build/next/idea.boy --using=learned next/tests/fresh/loading_bay.boy
```

The compiler generates `guess learned(k in 2..12) = (@0 / k)`. The positional input `@0` lets a rule about ticket zones compete on a loading dock. The new program needs three symbols, using divisor two instead of three. Idea files may contain only guesses. They have no authority to change the specification.

`derive` first finds a feasible channel size. It then seeks an expression meeting that size, independently of the table's symbol numbering. The bounded grammar combines early inputs, constants 0 through 12, arithmetic, `<` and `==` in at most seven nodes. Equal value vectors share an entry. A rejected merge supplies a set of histories that every future candidate must separate. Turning off this feedback takes full checks from 6 to 82 on rotations and from 6 to 38 on fare. These counts exclude the cost of constructing and screening expressions.

### What transferred?

The [first four](tests/authored/transfer.csv) and [next eight](tests/fresh/transfer.csv) programs came from separate authoring sessions given the language contract. These are internal tests. Their judges check the executables on all 703 legal pairs. The first judge also computes the optimum by covering inputs with receiver functions. The partition tests compare 10,000 small random relations with subset enumeration.

The trial compares empty memory with the two declarations derived from rotations and fare. Each imported setting costs one proposal. At 64 proposals both versions find a compact expression for 3 of 12 tasks. At 14,000 both find 6. On the loading dock, proposals fall from 34 to 12 but full checks rise from 4 to 12. On charging, proposals rise from 14 to 36. The extra hypotheses do not increase coverage. All twelve table implementations still work. Run `make next-test` to rebuild, check the binaries, reparse successful guesses and reproduce both CSV files in memory.
