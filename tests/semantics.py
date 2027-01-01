"""Observable semantics of checked Goodboy programs, independent of the arena."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]

MAIN = r'''
fn main() {
    if argc() != 0u {
        trap(arg(0u));
        return;
    }

    // Values are captured before the next operand. Every effect happens once.
    let counter = new int[1u];
    print(pair(tick(counter), tick(counter)));
    print(show(tick(counter) * 10 + tick(counter)));
    print(pair(counter[0u], tick(counter)));
    let box = new Row[1u];
    box[position(counter)].value = tick(counter);
    print(show(counter[0u]) + "/" + show(box[0u].value));
    if false && tick(counter) > 0 { print("unexpected"); }
    if true || tick(counter) < 0 { print(show(counter[0u])); }
    if false || true && tick(counter) == 8 { print("short"); }
    if true || parse("not a number") == 1 { print("safe"); }

    // main is compiled before the declarations in the other source file.
    let original = read_tree();
    let other = read_tree();
    var copy = original;
    copy.name = "copy";
    copy.children[0u].name = copy.children[0u].name + "!";
    print(original.name + "/" + other.name + "/" + copy.name);
    print(original.children[0u].name + "/" + show(len(original.children[0u].children)));
    print(show(len(original.children[1u].name)) + "/" + show(original.children[1u].value));
    let nested = new [int][2u];
    nested[1u] = counter;
    nested[1u][0u] = nested[1u][0u] + 1;
    print(show(len(nested[0u])) + "/" + show(counter[0u]));

    // A bound is captured on entry. A while condition is evaluated each time.
    var end = 4u;
    var sum = 0u;
    each i in end {
        end = 0u;
        if i == 2u { continue; }
        sum = sum + i;
    }
    while sum < 10u {
        sum = sum + 1u;
        if sum == 7u { break; }
    }
    { let sum = "inner"; print(sum); }
    print(show(sum));
    if even(10) && !even(11) { print("recursion"); }

    let s = "π\0a" + "bc";
    if s == "π\0abc" && s != "π\0abc!" {
        print(show(len(s)) + "/" + show(s[2u]) + "/" + slice(s, 3u, 6u));
    }
    print("Really??!");
    let x = 4;
    print(show(x--3));
    print(show(4294967295u + 1u) + "/" + show(u32(-1)));
    print(show(9223372036854775807 + 1));
    print(show(-9223372036854775808 / -1));
    print(show(-17 / 4) + "/" + show(-17 % 4));
    print(show((3u + 2u * 5u) << 1u));
}
'''

LIB = r'''
struct Row { value: int }
struct Tree { name: str, value: int, children: [Tree] }
fn read_tree() -> Tree {
    let label = read_line();
    let nodes = new Tree[2u];
    nodes[0u].name = slice(label, 1u, len(label));
    return Tree(label, 1, nodes);
}
fn pair(a: int, b: int) -> str { return show(a) + "/" + show(b); }
fn tick(a: [int]) -> int {
    a[0u] = a[0u] + 1;
    return a[0u];
}
fn position(a: [int]) -> u32 { return u32(tick(a) - 6); }
fn even(n: int) -> bool {
    if n == 0 { return true; }
    return odd(n - 1);
}
fn odd(n: int) -> bool {
    if n == 0 { return false; }
    return even(n - 1);
}
fn trap(mode: str) {
    let trees = new Tree[1u];
    if mode == "index" { print(trees[0u].children[0u].name); }
    if mode == "write" { trees[u32(-1)].name = "out of range"; }
    if mode == "byte" { print(show(trees[0u].name[0u])); }
    if mode == "slice" { print(slice("ab", 1u, 0u)); }
    if mode == "argument" { print(arg(argc())); }
    if mode == "shift" { print(show(1u << u32(parse("32")))); }
    if mode == "divide" { print(show(7 / parse("0"))); }
    if mode == "modulo" { print(show(7u % u32(parse("0")))); }
}
'''

EXPECTED = b"""1/2
34
4/5
7/7
7
short
safe
first/second/copy
irst!/0
0/0
0/9
inner
7
recursion
6/0/abc
Really??!
7
0/4294967295
-9223372036854775808
-9223372036854775808
-4/-1
26
"""

TRAPS = {
    "index": "index out of bounds",
    "write": "index out of bounds",
    "byte": "byte index out of bounds",
    "slice": "slice out of bounds",
    "argument": "argument index out of bounds",
    "shift": "shift count",
    "divide": "division by zero",
    "modulo": "division by zero",
}

# Each should fail in the Goodboy frontend with a source location, even if
# the invalid expression is in an uncalled function or a skipped RHS.
INVALID = [
    ("struct Bad { value int }\nfn main() {}", "expected"),
    ("struct Bad { child: Bad }\nfn main() {}", "recursive record"),
    ("fn main() { let n: int = 1u; }", "expected int"),
    ("fn main() { let n = 1; n = 2; }", "mutable"),
    ("fn main() { let n = new int[2u]; n = new int[0u]; }", "mutable"),
    ("fn main() { let n = Row(1); n.value = 2; }", "mutable"),
    ("fn main() { let n = Row(1); print(show(n.missing)); }", "no field"),
    ("fn main() { let n = Tree(1, 2, new Tree[0u]); }", "expected str"),
    ("fn main() { let n = 1; let n = 2; }", "duplicate"),
    ("fn main() { { let n = 1; } print(show(n)); }", "unknown variable"),
    ("fn main() { if 1 { print(\"no\"); } }", "expected bool"),
    ("fn main() { if false && 3 { print(\"no\"); } }", "expected bool"),
    ("fn main() { let n = print(\"no\"); }", "void"),
    ("fn main() { print(pair(1)); }", "expects"),
    ("fn main() { print(show(tick(new u32[1u]))); }", "expected [int]"),
    ("fn main() { let n = new int[1]; }", "expected u32"),
    ("fn main() { let n = new int[1u]; print(show(n[0])); }", "expected u32"),
    ("fn main() { let n = 1u << 32u; }", "shift count"),
    ("fn main() { let n = 4294967296u; }", "out of range"),
    ("fn main() { let n = 9223372036854775808; }", "out of range"),
    ("fn main() { break; }", "outside a loop"),
    ("fn f(n: int) -> int { if n == 0 { return 0; } }\nfn main() {}", "missing return"),
    ("fn f() -> int { return true; }\nfn main() {}", "expected int"),
]


def run(*args, data=b"", status=0, isolated=False):
    # No C compiler or utilities are reachable when running the type checker.
    env = {**os.environ, "CC": "/missing/goodboy-cc", "PATH": "/missing"} if isolated else None
    result = subprocess.run(args, input=data, capture_output=True, timeout=25, env=env)
    if result.returncode != status:
        raise SystemExit(f"{args}: expected {status}, got {result.returncode}: {result.stderr!r}")
    return result.stdout, result.stderr.decode(errors="replace")


def verify(compiler, directory):
    main = directory / "main program.boy"
    lib = directory / "lib.boy"
    app = directory / "app"
    main.write_text(MAIN)
    lib.write_text(LIB)
    run(compiler, "check", main, lib, isolated=True)
    for mode, files in (("build", (main, lib)), ("release", (lib, main))):
        run(compiler, mode, app, *files)
        out, err = run(app, data=b"first\r\nsecond")
        if out != EXPECTED or err:
            raise SystemExit(f"{mode}: expected {EXPECTED!r}, got {out!r}, stderr {err!r}")
        for arg, reason in TRAPS.items():
            out, err = run(app, arg, status=2)
            if out or reason not in err:
                raise SystemExit(f"{mode} {arg}: expected {reason!r}, got {out!r} {err!r}")
    for code, reason in INVALID:
        main.write_text("// Invalid module\n" + code + "\n")
        out, err = run(compiler, "check", main, lib, status=1, isolated=True)
        if out or reason not in err or not re.search(re.escape(str(main)) + r":[23]:[1-9]\d*: error:", err):
            raise SystemExit(f"{code}: expected located {reason!r}, got {out!r} {err!r}")
    # Duplicate declarations need a diagnostic pointing to the second file.
    main.write_text("fn main() {}\nfn odd(n: int) -> bool { return true; }\n")
    _, err = run(compiler, "check", lib, main, status=1, isolated=True)
    if f"{main}:2:" not in err or "duplicate declaration" not in err:
        raise SystemExit(f"bad cross-file diagnostic: {err!r}")
    print(f"checked semantics passed both builds, {len(TRAPS)} runtime traps each, "
          f"and {len(INVALID) + 1} independent frontend diagnostics")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path, nargs="?", default=ROOT / "build/goodboy")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="goodboy-semantics-") as tmp:
        verify(args.compiler.resolve(), Path(tmp))
