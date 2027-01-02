<img src="logo.svg" width="112" alt="Goodboy">

# Goodboy

**Intelligence, compiled.**

Goodboy is a statically typed programming language that compiles to native executables through C11. You can write functions, records and loops, or describe the result you want and let the compiler derive an implementation for a bounded set of inputs.

[Language reference](LANGUAGE.md) · [Programming guide](GUIDE.md) · [Examples](examples/) · [Contributing](CONTRIBUTING.md)

## Get started

The current development version is `0.4.3-dev`. Building the toolchain requires a POSIX shell, Make and a C11 compiler with 128-bit integer support. The compiler and generated programs run offline.

```sh
git clone https://github.com/catoncat/goodboy.git
cd goodboy
make -s -j1 kit
printf '2 + 3 * 4\n' | build/goodboy run examples/calc.boy
```

The [calculator](examples/calc.boy) prints `14`. To build a standalone executable, run `build/goodboy release build/calc examples/calc.boy`.

## From a specification to a function

How many boxes do you need if each holds twelve items? This function asks for the smallest count that fits the order.

```text
discover fn cartons(units: u32) -> u32 over (257u) {
    first boxes in 23u { boxes * 12u >= units }
}
```

For this example, Goodboy derives `(units + 11u) / 12u` and checks it against the specification for every input from 0 through 256. Outside that range, it executes the original search.

```sh
build/goodboy run --explain examples/cartons.boy
```

See the [complete program](examples/cartons.boy), [incremental updates](examples/event_charges.boy) and [decisions under uncertainty](examples/observatory.boy). The [language reference](LANGUAGE.md) describes the limits of each feature.
