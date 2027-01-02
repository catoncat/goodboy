#!/usr/bin/env python3
"""Run with Python 3.11 and an absolute path to goodboy. No dependencies."""
import argparse
import itertools
import os
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MASK = (1 << 32) - 1


def sheet(n, extra):
    if n == 0:
        return 1
    # Choose the largest allowed divisor for the row count.
    rows = max(r for r in range(1, min(n, extra + 1) + 1) if n % r == 0)
    return n // rows


def badge(site, gate, serial):
    base = (3 * site + 7 * gate + serial) & MASK
    # Crossing 2**32 also produces a multiple of ten (zero).
    return min((-base) % 10, (1 << 32) - base)


def shuttle(arrival, cancelled, idle, phase):
    period = idle + 1
    t = arrival + (-(arrival + phase) % period)
    return t + period if t == cancelled else t


def port(busy, maintenance):
    free = ~(busy | maintenance) & 255
    return (free & -free).bit_length() - 1


# File, exclusive domain, independent oracle, valid outside inputs, runtime errors.
CASES = [
    ("archive", (1025,), lambda n: max(0, n - 1).bit_length(),
     [(1025,), (2048,), (4096,)], [(4097,), (MASK,)]),
    ("ports", (128, 32), port,
     [(128, 0), (15, 112), (256, 128), (0, MASK - 1)], [(127, 128), (MASK, 0)]),
    ("contact_sheet", (17, 8), sheet,
     [(18, 1), (48, 2), (20, 9), (0, MASK)], [(17, 0), (31, 1), (1, MASK)]),
    ("badge", (10, 10, 10), badge,
     [(10, 0, 0), (1, 10, 7), (0, 0, MASK), (MASK, MASK, MASK)], []),
    ("shuttle", (8, 8, 4, 4), shuttle,
     [(8, 8, 3, 0), (15, 0, 0, 0), (1, 9, 4, 2), (0, 0, 1, 5)],
     [(16, 0, 0, 0), (15, 15, 0, 0), (0, 9, MASK, 0)]),
]


def ordinary(src):
    """Only for our positive fixtures, explicitly requested on the old snapshot."""
    rule = (r"discover (fn [^{}]+?) over \([^()]*\)\s*\{\s*"
            r"first (\w+) in (\d+u)\s*\{([^{}]+)\}\s*\}")
    loop = (r'\1 { each \2 in \3 { if \4 { return \2; } } '
            r'panic("no solution"); return 0u; }')
    result, count = re.subn(rule, loop, src)
    if count != 1:
        raise ValueError("expected one first declaration")
    return result


def command(*args, data="", reject=False):
    proc = subprocess.run(args, input=data, capture_output=True, text=True, timeout=30)
    if reject:
        if not 0 < proc.returncode < 128 or not proc.stderr.strip():
            raise AssertionError(f"expected diagnostic from {args}, input {data!r}: {proc}")
    elif proc.returncode:
        raise AssertionError(f"{args} failed ({proc.returncode}): {proc.stderr[:1200]}")
    return proc


def declaration(bound="3u", expr="k == x", dims="3u", params="x: u32", var="k"):
    return (f"discover fn probe({params}) -> u32 over ({dims}) {{\n"
            f"    first {var} in {bound} {{ {expr} }}\n}}\n")


def invalid():
    for bound in ["0u", "4097u", "4294967296u", "3", "x"]:
        yield "bound-" + bound, declaration(bound), None
    yield "domain-zero", declaration(dims="0u"), None
    yield "domain-size", declaration("1u", "true", "4097u"), None
    yield "work-limit", declaration("4096u", "true", "257u"), None
    yield "arity-zero", declaration("1u", "true", "", ""), None
    yield "arity-five", declaration("1u", "true", "1u,1u,1u,1u,1u",
                                    "a:u32,b:u32,c:u32,d:u32,e:u32"), None
    yield "arity-mismatch", declaration(dims="3u, 1u"), None
    yield "bad-parameter", declaration("1u", "true", "1u", "x: int"), None
    yield "bad-result", declaration().replace("-> u32", "-> int"), None
    yield "shadow", declaration(expr="x == 0u", var="x"), None
    yield "integer", declaration(expr="k + x"), None
    yield "name", declaration(expr="k == missing"), None
    yield "call", "fn ok(x: u32) -> bool { return true; }\n" + declaration(expr="ok(k)"), None
    yield "prefix", declaration().replace("first", "let q = x; first"), None
    yield "suffix", declaration().replace("}\n}", "} return 0u;\n}"), None
    yield "semicolon", declaration().replace("}\n}", "};\n}"), None
    # Each bad input is unique, and its decimal value is absent from the source.
    yield "no-solution", declaration("3u", "x < 34u || k == x - 34u", "38u"), (37,)
    yield "corner", declaration("1u", "x < 10u + 1u || y < 12u + 1u",
                                "12u, 14u", "x: u32, y: u32"), (11, 13)
    yield "early-trap", declaration("4u", "k == 3u || 1u / (x + k - 41u) == 7u", "40u"), (39,)
    yield "shift-trap", declaration("2u", "(1u << (x + 9u)) != 0u", "24u"), (23,)


def run(goodboy, tmp, loops, flags):
    source = tmp / "case.boy"
    app = tmp / "app"
    mode = "loops" if loops else ("source" if flags else "default")

    def compile_case(src, action="build"):
        source.write_text(ordinary(src) if loops else src)
        command(goodboy, action, app, *flags, source)

    samples = failures = 0
    for name, dims, oracle, outside, errors in CASES:
        compile_case((HERE / (name + ".boy")).read_text())
        points = list(itertools.product(*map(range, dims))) + outside
        data = "".join(" ".join(map(str, row)) + "\n" for row in points)
        answers = command(app, data=data).stdout.splitlines()
        if len(answers) != len(points):
            raise AssertionError(f"{mode}/{name}: {len(answers)} lines for {len(points)} inputs")
        for row, answer in zip(points, answers):
            expected = str(oracle(*row))
            if answer != expected:
                raise AssertionError(f"{mode}/{name}{row}: {answer!r}, expected {expected}")
        for row in errors:
            proc = command(app, data=" ".join(map(str, row)) + "\n", reject=True)
            if proc.stdout:
                raise AssertionError(f"{mode}/{name}{row}: result despite error {proc.stdout!r}")
        samples += len(points)
        failures += len(errors)
        print(f"{mode}/{name}: {len(points)} results, {len(errors)} runtime errors", flush=True)

    # Exactly 2**20 evaluations at the upper limit. The third case must not
    # touch the zero divisors at the winning or the following candidate.
    for src, arg, value in [
        (declaration("1u", "true", "1u"), 0, 0),
        (declaration("4096u", "k == 4095u", "256u"), 255, 4095),
        (declaration("4u", "k == x || 1u / (x - k) == 2u || 1u / (x + 1u - k) == 2u"), 2, 2),
    ]:
        src += f"fn main() {{ print(show(probe({arg}u))); }}\n"
        compile_case(src, "release")
        if command(app).stdout != f"{value}\n":
            raise AssertionError(f"{mode}: boundary failed: {src}")

    negatives = 0
    if not loops:
        # Use the small short-circuit probe as a positive control for the CLI.
        command(goodboy, "check", *flags, source)
        if not command(goodboy, "emit", *flags, source).stdout.strip():
            raise AssertionError(f"{mode}: emit produced no code")
        if command(goodboy, "run", *flags, source).stdout != "2\n":
            raise AssertionError(f"{mode}: run failed")
        for name, src, witness in invalid():
            source.write_text(src + "fn main() {}\n")
            try:
                err = command(goodboy, "check", *flags, source, reject=True).stderr
                diagnostic = err.replace(str(source), "")
                for coordinate in witness or ():
                    if not re.search(rf"(?<!\d){coordinate}(?!\d)", diagnostic):
                        raise AssertionError(f"missing counterexample {witness}: {err}")
            except AssertionError as e:
                raise AssertionError(f"{mode}/{name}: {src}\n{e}") from e
            negatives += 1
    print(f"{mode}: {samples} results, {failures} runtime errors, 3 boundaries, {negatives} rejections")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("goodboy", type=Path)
    parser.add_argument("--loops", action="store_true", help="only smoke-test ordinary loops on a legacy compiler")
    args = parser.parse_args()
    if not args.goodboy.is_absolute() or not os.access(args.goodboy, os.X_OK):
        parser.error("supply the absolute path of an executable goodboy")
    with tempfile.TemporaryDirectory(prefix=".first-", dir=Path.cwd()) as folder:
        os.environ["TMPDIR"] = folder
        os.environ["CLANG_MODULE_CACHE_PATH"] = folder + "/modules"
        run(args.goodboy, Path(folder), args.loops, [])
        if not args.loops:
            run(args.goodboy, Path(folder), False, ["--discovery=source"])


if __name__ == "__main__":
    main()
