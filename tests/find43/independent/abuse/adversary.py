#!/usr/bin/env python3
"""Black-box semantic tests for discovery. Python 3.11, no dependencies."""
import argparse
import itertools
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

M = (1 << 32) - 1
DIV = "division by zero"
SHIFT = "shift count outside 0..31"
CASES = {}


def case(name, dims, body, oracle, extra=()):
    CASES[name] = dims, body, oracle, extra


def lazy(x, y):
    if x == 0 or (y < 32 and (M // x >> y) != 0):
        return 7 if y == 0 else x % y
    return M if y >= 32 else (1 << y) & M


case("lazy", (7, 35), """
    let ok = x == 0u || y < 32u && (4294967295u / x >> y) != 0u;
    if !!ok {
        if y != 0u && true { return x % y; }
        return 7u;
    } else {
        if !(y < 32u) || false { return 4294967295u; }
        return 1u << y;
    }""", lazy, [(M, 31), (0, M), (M, 0)])

case("dead", (4,), """
    if false && 12u / 0u > x { return 9u; }
    if true || (x << (x + 32u)) == 0u { return x; }
    return 3u % 0u;""", lambda x: x)


def shadow(x, y):
    outer = (x + 10) & M
    if x < y and y & 1:
        return ((outer + y) * 3 + outer) & M
    if x >= y and x == y:
        return (y - outer) & M
    return (outer ^ x) & M


case("shadow", (9, 6), """
    let a = x + 10u;
    if x < y {
        let x = a + y;
        if (y & 1u) == 1u {
            let a = x * 3u + a;
            return a;
        }
    } else {
        let a = y - a;
        if x == y { return a; }
    }
    return a ^ x;""", shadow, [(M, M), (M-1, M), (123, 78)])

def precedence(x, y, z):
    a = ((M - x - 3*y + z) << (1 + z % 3)) & M
    b = (((a >> 2) & 255) ^ x) | y
    if (x < y) == (z < 2):
        return b
    d = (z + 1) & M
    return (b // 15 + (101 % d) * x) & M if d else DIV


case("precedence", (17, 5, 3), """
    let a = 4294967295u - x - y * 3u + z << 1u + z % 3u;
    let b = a >> 2u & 255u ^ x | y;
    if x < y == !(z >= 2u) { return b; }
    return b / 3u / 5u + 101u % (z + 1u) * x;""",
     precedence, [(M, M, M-1), (0, 1, M)])


def wrap(x):
    p = ((x - 1) * 2147483651) & M
    # Adding the high bit inverts it.
    return p // 7 if p >= 2**31 else ((p & 1) << 31) + 1


case("wrap", (32,), """
    let p = (x + 4294967295u) * 2147483651u;
    let q = (p + 2147483648u) >> 31u;
    if p > 2147483647u { return p / 7u - q; }
    return (p << 31u) | q;""",
     wrap, [(2147483648,), (2147483647,), (M-1,)])


case("singleton", (1,), "return 42u / (1u - x);",
     lambda x: DIV if x == 1 else 42 // ((1-x) & M))

case("box", (2, 3, 5, 7), """
    if x < 2u && y < 3u && z < 5u && w < 7u {
        let p = x * 35u + 4u * y;
        return p - 34u * x - y * 3u + z + w;
    }
    if w == 7u { return 2u >> (w + 25u); }
    return 4096u + x * 11u + y * 13u + z * 17u + w * 19u;""",
     lambda x,y,z,w: x+y+z+w if x<2 and y<3 and z<5 and w<7 else
     SHIFT if w==7 else (4096+11*x+13*y+17*z+19*w)&M,
     [(1, 2, 4, 7), (0, 0, 5, 1), (M, M, M, M)])

case("sparse", (8, 16, 4, 8), """
    let code = ((x * 16u + y) * 4u + z) * 8u + w;
    if code == 2915u { return 4294967295u; }
    return (x + z) + y - z + w - y;""",
     lambda x,y,z,w: M if (512*x+32*y+8*z+w)&M == 2915 else (x+w)&M)

case("unused", (53, 4), """
    if x == 47u && y == 3u { let discarded = x % (y - 3u); }
    return x + y;""", lambda x,y: DIV if (x,y)==(47,3) else (x+y)&M)

for first in ("div", "shift"):
    a, b = "17u / x", "1u << (y + 31u)"
    if first == "shift":
        a, b = b, a

    def ordered(x, y, first=first):
        bits = (y + 31) & M
        if not x and (first == "div" or bits < 32):
            return DIV
        if bits >= 32:
            return SHIFT
        return (17 // x + (1 << bits)) & M

    case(first + "first", (3, 2), f"return ({a}) + ({b});", ordered,
         [(0, 1), (0, M), (M, 1), (1, 2147483648)])

case("statements", (3, 3), """
    let ignored = 15u % x;
    let mask = 8u >> (32u - y);
    if y > 1u { return x; }
    return mask;""",
     lambda x,y: DIV if not x else SHIFT if ((32-y)&M) >= 32 else
     x if y > 1 else 0)

# Each initializer reads the previous binding. Fall-through must restore it.
nested = "return a;"
for level in range(12, 0, -1):
    nested = (f"if x >= {level}u {{ let a = a + {level}u; {nested} }} "
              "else { let a = x == 0u; if a { return 99u; } } return a;")
case("nested", (15,), "let a = x; " + nested,
     lambda x: (x + sum(range(1, min(x, 12) + 1))) & M if x else 99)

case("late", (4096,), """
    if x != 4095u { return 7u; }
    return 7u >> (x - 4063u);""", lambda x: SHIFT if x == 4095 else 7)

# A deterministic, high-entropy function to exercise unsuccessful search.
rng = random.Random(191)
values = [rng.getrandbits(32) for _ in range(256)]


def tree(lo, hi):
    if hi == lo + 1:
        return f"return {values[lo]}u;"
    mid = (lo + hi) // 2
    return f"if x < {mid}u {{ {tree(lo, mid)} }} else {{ {tree(mid, hi)} }}"


case("residual", (256,), tree(0, 256), lambda x: values[min(x, 255)])


def source(names, plain):
    functions, calls = [], []
    for i, name in enumerate(names):
        dims, body, _, _ = CASES[name]
        args = ", ".join(c + ": u32" for c in "xyzw"[:len(dims)])
        box = ", ".join(f"{d}u" for d in dims)
        prefix, suffix = ("", "") if plain else ("discover ", f" over ({box})")
        functions.append(f"{prefix}fn {name}({args}) -> u32{suffix} {{ {body} }}")
        inputs = ", ".join(["u32(parse(read_line()))"] * len(dims))
        calls.append(f"if k == {i} {{ print(show(int({name}({inputs})))); }}")
    return "\n".join(functions + [
        "fn main() { while true { let s = read_line(); if eof() { break; }",
        "let k = parse(s);", *calls, "} }", ""])


def vectors(names):
    good, traps = [], []
    for i, name in enumerate(names):
        dims, _, oracle, extra = CASES[name]
        points = itertools.product(*map(range, dims))
        edges = [tuple(v if j == axis else 0 for j in range(len(dims)))
                 for axis, d in enumerate(dims) for v in (d, d+1, M)]
        for p in dict.fromkeys(itertools.chain(points, edges, extra)):
            result = oracle(*p)
            data = "".join(f"{v}\n" for v in (i, *p))
            (traps if isinstance(result, str) else good).append((name, p, result, data))
    return good, traps


def negatives(plain):
    head = "fn bad(x: u32) -> u32"
    annotated = "discover " + head + " over (4u)"
    common = {
        "shift-literal": "return x << 32u;",
        "duplicate-let": "let t = x; let t = 2u; return t;",
        "scope-leak": "if x > 1u { let y = x; } return y;",
        "missing-return": "if x == 0u { return x; }",
        "bool-return": "return x < 2u;",
        "integer-condition": "if x { return 1u; } return x;",
        "mixed-types": "return x + 1;",
        "bad-dead-arm": "if false { return missing; } return x;",
        "reassign-let": "let a = x; a = 1u; return a;",
        "oversize": "return 4294967296u;",
    }
    for label, body in common.items():
        yield label, (head if plain else annotated) + " { " + body + " }"
    if plain:
        return
    for label, ext in {
        "zero": "0u", "empty": "", "signed": "4", "var-bound": "x",
        "expression": "2u + 2u", "too-many": "2u, 3u", "huge": "4097u",
        "wide": "4294967296u", "negative": "-1u",
    }.items():
        yield label, f"discover {head} over ({ext}) {{ return x; }}"
    for label, ext in [("product", "65u, 64u"), ("overflow", "65536u, 65536u"),
                       ("short", "4u"), ("zero-axis", "1u, 0u")]:
        yield label, f"discover fn bad(x: u32, y: u32) -> u32 over ({ext}) {{ return x; }}"
    yield "absent", f"discover {head} {{ return x; }}"
    yield "arity0", "discover fn bad() -> u32 over () { return 1u; }"
    yield "arity5", ("discover fn bad(a:u32,b:u32,c:u32,d:u32,e:u32) -> u32 "
                     "over (1u,1u,1u,1u,1u) { return a; }")
    yield "arg-type", "discover fn bad(x: int) -> u32 over (1u) { return 1u; }"
    yield "result-type", "discover fn bad(x: u32) -> int over (1u) { return 1; }"
    yield "duplicate-arg", "discover fn bad(x:u32,x:u32) -> u32 over (2u,2u) { return x; }"
    yield "over-only", head + " over (4u) { return x; }"
    for label, body in {
        "mutable": "var a = x; return a;",
        "write-arg": "x = 0u; return x;",
        "loop": "while false { return 1u; } return x;",
        "io": 'print("side"); return x;',
        "call": "return helper(x);",
        "dead-call": "if false { return helper(x); } return x;",
        "non-u32-let": "let t = 9; return x;",
    }.items():
        yield label, "fn helper(n:u32) -> u32 { return n; }\n" + annotated + " { " + body + " }"


def execute(argv, data="", *, root):
    return subprocess.run(argv, input=data, capture_output=True, text=True,
                          timeout=20, cwd=root, errors="replace")


def verify(label, argv, good, traps, root):
    q = execute(argv, "".join(row[3] for row in good), root=root)
    actual = q.stdout.splitlines()
    for i, (name, point, expected, _) in enumerate(good):
        got = actual[i] if i < len(actual) else "<missing>"
        if got != str(expected):
            raise ValueError(f"{label} {name}{point} expected {expected}, got {got!r} "
                             f"exit={q.returncode} {q.stderr[:300]}")
    if q.returncode or len(actual) != len(good):
        raise ValueError(f"{label} exit={q.returncode} lines={len(actual)} {q.stderr[:300]}")
    for name, point, expected, data in traps:
        q = execute(argv, data, root=root)
        if (q.returncode != 2 or q.stdout or
                q.stderr.strip() != "goodboy: " + expected):
            raise ValueError(f"{label} {name}{point} expected trap {expected!r}, "
                             f"got exit={q.returncode} out={q.stdout[:80]!r} err={q.stderr[:300]!r}")
    print(f"PASS {label}: values={len(good)} traps={len(traps)}", flush=True)


def suite(args, root):
    tool = args.goodboy.resolve()
    names = [args.case] if args.case else list(CASES)
    src = root / "suite.boy"
    src.write_text(source(names, args.plain))
    good, traps = vectors(names)
    errors = []
    modes = [("plain", [])] if args.plain else [
        ("default", []), ("source", ["--discovery=source"])]
    for mode, flags in modes:
        for cmd in ("check", "build", "release", "emit", "run"):
            app = root / "app"
            opts = [app] if cmd in ("build", "release") else []
            explain = cmd == "emit" and mode == "default"
            argv = [tool, cmd, *opts, *flags, *(["--explain"] if explain else []), src]
            label = mode + "/" + cmd
            try:
                if cmd == "run":
                    # Check runtime dispatch through the driver once, without recompiling per trap.
                    verify(label, argv, good, [], root)
                    continue
                if opts:
                    app.unlink(missing_ok=True)
                q = execute(argv, root=root)
                if q.returncode:
                    raise ValueError(f"{label} rejected legal suite exit={q.returncode} {q.stderr[-450:]}")
                if opts:
                    verify(label, [app], good, traps, root)
                if cmd == "emit":
                    if not q.stdout.strip() or (explain and not q.stderr.strip()):
                        raise ValueError(f"{label} missing emitted code or --explain diagnostic")
                    if explain:
                        print("EXPLAIN sample:", q.stderr[:350].strip())
            except (ValueError, OSError, subprocess.TimeoutExpired) as err:
                errors.append(str(err))
                if cmd == "check":
                    break
        if args.case:
            continue
        bad = root / "bad.boy"
        rejected = 0
        for why, declaration in negatives(args.plain):
            bad.write_text(declaration + "\nfn main() {}\n")
            q = execute([tool, "check", *flags, bad], root=root)
            if (q.returncode not in (1, 2) or not q.stderr.strip() or
                    "usage: goodboy" in q.stderr.lower() or "goodboy: division by zero" in q.stderr):
                errors.append(f"{mode}/check {why}: expected source rejection, "
                              f"exit={q.returncode} {q.stderr[:150]!r}")
            else:
                rejected += 1
        print(f"{mode}/check: rejected={rejected}", flush=True)
    for err in errors:
        print("FAIL", err, file=sys.stderr)
    return int(bool(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("goodboy", type=Path, help="path to the Goodboy driver")
    parser.add_argument("--plain", action="store_true", help="unannotated original compiler baseline")
    parser.add_argument("--case", choices=CASES, help="isolate one positive case and omit negatives")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=Path.cwd(), prefix=".adversary-") as td:
        root = Path(td)
        os.environ.update(TMPDIR=td, CLANG_MODULE_CACHE_PATH=td + "/cache", OMP_NUM_THREADS="1")
        try:
            return suite(args, root)
        except (OSError, subprocess.TimeoutExpired) as err:
            print("ERROR", err, file=sys.stderr)
            return 2


if __name__ == "__main__":
    sys.exit(main())
