"""End-to-end Goodboy frontend regressions. Run with python3 tests/frontend.py [goodboy]."""

import argparse
from pathlib import Path
import subprocess
import tempfile


GOOD = r"""
job direct(n) { vec U v(n); return v[n]; }
job parens(n) { vec U v(n); return ((v))[n]; }
job cast(n) { vec U v(n); return (U)(v)[n]; }
job nested(n) { vec U v(n); return (int)((v))[n]; }
job sorted(n) { rank k, p by i in (n) using (i); return k[p[n]]; }
job branch(n) { vec U v(n); if (n) (v)[n] = 2; return 7; }
static U *_pass(U *v) { return v; }
job invoke(n) { vec U v(1); v[0] = n; return _pass(v)[0]; }
job compare(n) { vec U v(n); U y = n; return y-- > v[n]; }
job once(n) {
    U limit = n, writes = 0, reads = 0, sum = 0;
    vec U v(n++);
    each i in limit-- { v[writes++] = i + 1; }
    each j in writes { sum += v[reads++]; }
    return n * 10000 + limit * 1000 + writes * 100 + reads * 10 + sum;
}
job literals(x) {
    /* job " #include [ } __ra_ */
    const char *s = "vec \" #include // each ] __ra_";
    // vec U v(x); unmatched { " #include
    return x + (s[4] == '"') + ('\'' == 39) + (s[0] == 'v');
}
typedef struct { U v[2]; } Pair;
job member(x) {
    vec U v(1);
    Pair p = {{0, x}};
    Pair *q = &p;
    v[0] = 1;
    return v[0] + q->v[1] + p.v[1];
}
job clean(x) {
    vec U v(1);
    U old = v[0];
    v[0] = x;
    return old;
}
"""

INVALID = (
    ("job f(n) { vec U v(n); { U __ra_n_v = n+1; return v[n]; } }", "reserved compiler prefix"),
    ('#include <stdio.h>\njob f(n) { return n; }', "preprocessor"),
    ("job f(n) { vec U v(n); return v<:n:>; }", "digraphs"),
    ("%:define N 2\njob f(n) { return N; }", "digraphs"),
    ("job f(n) { return n ??! n; }", "trigraphs"),
    ("job f(n) { return n" + chr(92) + "\n; }", "line splices"),
    ("typedef U Len; job f(n) { vec U v(n); return (Len)(v)[n]; }", "ambiguous"),
    ("job f(n) { rank k, p by i in (n) using (i); return p[k; }", "mismatched"),
    ("job f(n) { return n; } /* never closed", "unterminated comment"),
    ("job f(n) { U value = (Buf){0}; return value; }", None),
)


def run(*args, data="", reject=False, message=None):
    result = subprocess.run(args, input=data, text=True, capture_output=True, timeout=20)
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
    run(compiler, mode, app, source)
    expected = [53450, 12, 15, 0, 0, 7, 19]
    questions = "once 4\nliterals 9\nmember 7\nclean 42\nclean 17\nbranch 0\ninvoke 19\n"
    out = run(app, data=questions)
    if out != "".join(f"{v:08x}\n" for v in expected):
        raise SystemExit(f"wrong semantics for {questions!r}: {out!r}")
    for question in ("direct 0", "direct 3", "parens 3", "compare 3", "branch 2",
                     "cast 1", "nested 1", "sorted 271"):
        if run(app, data=question + "\n", reject=True, message="index out of bounds"):
            raise SystemExit(f"unexpected answer on bounds failure: {question}")

    # Check both frontend rejection and a native backend type error.
    previous = app.read_bytes()
    for text, diagnostic in INVALID:
        source.write_text(text + "\n")
        run(compiler, mode, app, source, reject=True, message=diagnostic)
        if app.read_bytes() != previous or any(app.parent.glob(".goodboy.*")):
            raise SystemExit(f"failed build replaced its output or left scratch files: {text}")
    if run(app, data=questions) != out:
        raise SystemExit("previous executable no longer works")
    print("frontend: checked indexing, single evaluation, literals, scope, diagnostics and atomic rebuilds")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path, nargs="?", default=Path("build/goodboy"))
    parser.add_argument("--mode", choices=("build", "release"), default="build")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="goodboy-frontend-") as work:
        check(args.compiler.resolve(), Path(work), args.mode)
