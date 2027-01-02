<img src="logo.svg" width="104" alt="Goodboy">

# Goodboy

Goodboy is an experimental programming language for describing results and discovering algorithms that produce them. It compiles to native programs through C11.

Write programs with typed functions, records and arrays. When several implementations could satisfy a requirement, describe the allowed results and give the compiler a [method for discovering an implementation](METHODS.md). The compiler can reject a proposal with a concrete counterexample.

[Get started](GUIDE.md) · [Language reference](LANGUAGE.md) · [Commands](COMMANDS.md) · [Examples](examples/) · [Research](DISCOVERY.md) · [Contributing](CONTRIBUTING.md)

## A function with a search space

How many boxes do you need for an order if each box holds twelve items? In Goodboy you can ask for the smallest count that fits.

```text
discover fn cartons(units: u32) -> u32 over (257u) {
    first boxes in 23u { boxes * 12u >= units }
}
```

The first guess, one box per item, fails at two items. The compiler tries `(units + 11u) / 12u` and checks it against the original search for every input from 0 through 256. Outside that range, the program runs the original search.

[Worlds, intents and beliefs](LANGUAGE.md#worlds-intents-and-beliefs) let a program keep revision history, suspend work across ticks and revise predictions from observed outcomes.

## Build and run

You need a POSIX shell, Make and a C11 compiler with 128-bit integer support. The symbolic compiler for branching histories also uses Python 3.11 or later. Compilation and execution work offline.

```sh
git clone https://github.com/catoncat/goodboy.git
cd goodboy
make
build/goodboy run --explain examples/cartons.boy
```

The [complete example](examples/cartons.boy) prints `0`, `2`, `22` and `22`, one per line. The last call passes 263 items and exercises the fallback. The compiler writes its search and verification trace to standard error.

## What else can you write?

- [A voting experiment](LANGUAGE.md#testing-assumptions) reduces a failed assumption to a set of ballots that can be checked by hand.
- [A split decision](METHODS.md#a-decision-split-across-two-places) finds what a sender has to communicate before a receiver learns the rest of the input.
- [A command-line ledger](GUIDE.md#work-with-records-and-arrays) uses ordinary functions, records, arrays and integer arithmetic across two files.
- [A running total](GUIDE.md#maintain-a-result-as-data-changes) starts as a batch calculation. The compiler derives the state needed to handle appends and undo.
- [A telescope controller](GUIDE.md#choose-a-question-under-a-budget) specifies which facts justify an action and how much each measurement costs. The compiler determines what to ask next.

The [language reference](LANGUAGE.md) describes the supported fragments and their limits. The [experiment index](RESEARCH.md) separates shipped features from research prototypes and records cases where a verified implementation was slower.
