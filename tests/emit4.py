#!/usr/bin/env python3
"""Exercise checked expression lowering in both build modes."""
import argparse
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

PROGRAM = r'''
fn touch(a: [int]) -> int {
    a[0u] = a[0u] + 1;
    return a[0u];
}
fn join(x: int, y: int) -> int { return x * 100 + y; }
fn wide(PARAMETERS) -> int { return p0 + p63; }

fn main() {
    var limit = 5u;
    var seen = 0u;
    each i in limit {
        limit = 0u;
        seen = seen + i + 1u;
    }
    print(show(seen));
    let truth = true;
    if seen == seen && !(seen != seen) && seen <= seen && seen >= seen
        && !(seen < seen || seen > seen) && truth == truth {
        print("equal");
    }
    let a = new int[1u];
    a[0u] = 4;
    let b = a;
    print(show(join(a[0u], touch(b))));
    print(show(a[0u] * 10 + touch(b)));

    var k = 4u;
    var mul = 3u;
    var initial = 2u;
    fold total from initial by p in k times mul {
        k = 0u;
        mul = 1u;
        initial = 0u;
        yield p + 1u;
    }
    print(show(total));
    print(show(wide(ARGUMENTS)));
    print(show(len("LONG_STRING")));
    print(show(1u | 8u ^ 6u & 7u << 1u + 4u % 2u * 2u));
    if 5u > 9u >> 1u && 7u != 2u || false { print("precedence"); }
}
'''
EXPECTED = b"15\nequal\n405\n56\n220\n-2\n3072\n15\nprecedence\n"
BAD = [
    ("let x = 3u; x = 2u;", "mutable"),
    ("let x = 1u << 32u;", "shift count"),
    ("if true || 8u { print(\"bad\"); }", "expected bool"),
    ("let x = 9223372036854775808;", "out of range"),
]


def verify(compiler, work):
    src, app = work / "test.boy", work / "app"
    code = PROGRAM.replace("PARAMETERS", ", ".join(f"p{i}: int" for i in range(64)))
    code = code.replace("ARGUMENTS", ", ".join(["9223372036854775807"] * 64))
    src.write_text(code.replace("LONG_STRING", "abcdef" * 512))
    run([compiler, "check", src], check=True, timeout=25)
    for mode in ("build", "release"):
        run([compiler, mode, app, src], check=True, timeout=45)
        result = run([app], capture_output=True, check=True, timeout=5)
        if result.stdout != EXPECTED or result.stderr:
            raise SystemExit(f"{mode} gave {result.stdout!r}, {result.stderr!r}")
    for statement, message in BAD:
        src.write_text("fn main() {\n" + statement + "\n}\n")
        result = run([compiler, "check", src], capture_output=True, text=True, timeout=25)
        if (result.returncode != 1 or result.stdout or message not in result.stderr
                or f"{src}:2:" not in result.stderr):
            raise SystemExit(f"{statement} gave {result!r}")
    print("both builds passed snapshots, self-comparisons, aliases, long arguments, "
          "large output and precedence, plus 4 located diagnostics")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path, nargs="?",
                        default=Path(__file__).resolve().parents[1] / "build/goodboy")
    with TemporaryDirectory(prefix="goodboy-emit-") as tmp:
        verify(parser.parse_args().compiler.resolve(), Path(tmp))
