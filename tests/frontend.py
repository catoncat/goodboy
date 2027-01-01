"""End-to-end Goodboy frontend regressions. Run with python3 tests/frontend.py [goodboy]."""

import argparse
from pathlib import Path
import subprocess
import tempfile


GOOD = r"""
fn pass(a: [u32]) -> [u32] { return a; }
job direct(n: u32) -> u32 { let v = new u32[n]; return v[n]; }
job parens(n: u32) -> u32 { let v = new u32[n]; return ((v))[n]; }
job cast(n: u32) -> u32 { let v = new u32[n]; return u32(int((v)[n])); }
job nested(n: u32) -> u32 { let v = new u32[n]; return pass(pass(v))[n]; }
job sorted(n: u32) -> u32 {
    rank k, p by i in n { yield i; }
    return k[p[n]];
}
job branch(n: u32) -> u32 {
    let v = new u32[n];
    if n != 0u { (v)[n] = 2u; }
    return 7u;
}
job invoke(n: u32) -> u32 {
    let v = new u32[1u];
    pass(v)[0u] = n;
    return v[0u];
}
job compare(n: u32) -> u32 {
    let v = new u32[n];
    return u32(n > v[n]);
}
fn post(t: [u32], index: u32, delta: u32) -> u32 {
    let old = t[index];
    t[index] = old + delta;
    return old;
}
job once(n: u32) -> u32 {
    let t = new u32[4u];
    t[0u] = n;
    t[1u] = n;
    let v = new u32[post(t, 0u, 1u)];
    each i in post(t, 1u, 4294967295u) { v[post(t, 2u, 1u)] = i + 1u; }
    var sum = 0u;
    each j in t[2u] { sum = sum + v[post(t, 3u, 1u)]; }
    return t[0u]*10000u + t[1u]*1000u + t[2u]*100u + t[3u]*10u + sum;
}
job literals(x: u32) -> u32 {
    /* job " #include [ } __ra_ */
    let s = "vec \" #include // each ] __ra_";
    // vec U v(x); unmatched { " #include
    return x + u32(s[4u] == 34u) + u32("'"[0u] == 39u) + u32(s[0u] == 118u);
}
struct Pair { v: [u32] }
job member(x: u32) -> u32 {
    let v = new u32[1u];
    v[0u] = 1u;
    let p = Pair(new u32[2u]);
    let q = p;
    {
        let v = q.v;
        v[1u] = x;
    }
    return v[0u] + q.v[1u] + p.v[1u];
}
job clean(x: u32) -> u32 {
    let v = new u32[1u];
    let old = v[0u];
    v[0u] = x;
    return old;
}
job order(x: u32) -> u32 {
    let t = new u32[1u];
    let row = new u32[2u];
    row[post(t, 0u, 1u)] = post(t, 0u, x);
    return row[0u] * 100u + t[0u];
}
"""

INVALID = (
    ('job f(n) { return n; }', "expected ':'"),
    ('static U value(U x) { return x; }', "expected 'fn'"),
    ('#include <stdio.h>\nfn main() {}', "preprocessor"),
    ('job f(n: u32) -> u32 { vec U v(n); return v[n]; }', "unknown variable"),
    ('job f(n: u32) -> u32 { return n; } /* never closed', "unterminated comment"),
    ('job f(n: u32) -> u32 { let v = new u32[n]; return v[n; }', "mismatched"),
    ('job f(n: u32) -> u32 { return n + 1; }', "expected u32"),
    ('job f(n: u32) -> u32 { let x = n; let x = n; return x; }', "duplicate binding"),
    ('job f(n: u32) -> u32 { if false { return true; } return n; }', "expected u32"),
    ('fn main() { print("no ending); }', "newline in literal"),
)


def run(*args, data="", reject=False, message=None):
    result = subprocess.run(args, input=data, text=True, capture_output=True, timeout=30)
    if (result.returncode != 0) != reject or result.returncode < 0 or (
        message and message not in result.stderr
    ):
        raise SystemExit(f"{args} input {data!r}, status {result.returncode}, "
                         f"stdout {result.stdout!r}, stderr {result.stderr!r}")
    return result.stdout


def check(compiler, root, mode):
    source = root / "module with spaces.boy"
    app = root / "output dir" / "test program"
    source.write_text(GOOD)
    run(compiler, "check", source)
    run(compiler, mode, app, source)
    expected = [53450, 12, 15, 0, 0, 7, 19, 107]
    questions = "once 4\nliterals 9\nmember 7\nclean 42\nclean 17\nbranch 0\ninvoke 19\norder 6\n"
    out = run(app, data=questions)
    if out != "".join(f"{v:08x}\n" for v in expected):
        raise SystemExit(f"wrong semantics for {questions!r}: {out!r}")
    for question in ("direct 0", "direct 3", "parens 3", "compare 3", "branch 2",
                     "cast 1", "nested 1", "sorted 271"):
        if run(app, data=question + "\n", reject=True, message="index out of bounds"):
            raise SystemExit(f"unexpected answer on bounds failure: {question}")

    # A successful build may have a sibling object cache. Temporary work
    # directories must disappear and all failed builds must leave the app intact.
    previous = app.read_bytes()
    for text, diagnostic in INVALID:
        source.write_text(text + "\n")
        run(compiler, "check", source, reject=True, message=diagnostic)
        run(compiler, mode, app, source, reject=True, message=diagnostic)
        if app.read_bytes() != previous or any(app.parent.glob(".goodboy.*")):
            raise SystemExit(f"failed build replaced its output or left scratch files: {text}")
    if run(app, data=questions) != out:
        raise SystemExit("previous executable no longer works")
    print(f"frontend {mode}: checked indexing, aliases, evaluation order, scope, diagnostics and atomic rebuilds")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path, nargs="?", default=Path("build/goodboy"))
    parser.add_argument("--mode", choices=("build", "release"), default="build")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="goodboy-frontend-") as work:
        check(args.compiler.resolve(), Path(work), args.mode)
