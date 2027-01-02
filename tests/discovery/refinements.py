"""Replay question strategies and check that the search cannot leak information."""
from itertools import product
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
DRIVER = Path(sys.argv[1]).resolve()
IDEAS = ROOT / "stdlib/methods/split.boy"


def run(*args, status=0, data=""):
    p = subprocess.run(args, input=data, text=True, capture_output=True, timeout=10)
    if p.returncode != status:
        raise AssertionError((args, p.returncode, p.stderr))
    return p


def plans(tmp):
    for source, counts in [("rooms", (7, 2, 2)), ("labs", (2, 3, 3)), ("relays", (44, 23, 8))]:
        file = ROOT / "examples" / f"{source}.boy"
        log = run(DRIVER, "build", tmp / source, "--explain", "--refine",
                  f"--ideas={IDEAS}", file).stderr
        found = tuple(map(int, re.findall(r"^try .*: valid with (\d+) symbols", log, re.M)))
        assert found == counts, log
        exact = run(DRIVER, "check", "--explain", file).stderr
        assert f"symbols {min(counts)}; minimal yes" in exact
        print(source, "symbol counts by method", *counts)
    rows = list(product(range(8), range(7), range(2), range(7)))
    data = "".join(" ".join(map(str, r)) + "\n" for r in rows)
    lines = run(tmp / "relays", data=data).stdout.splitlines()
    assert len(lines) == len(rows)
    sent, replies = {}, {}
    for (home, pivot, reserve, t), line in zip(rows, lines):
        code, result = map(int, line.split())
        assert sent.setdefault((home, pivot, reserve), code) == code
        assert replies.setdefault((code, t), result) == result
        away = list(range(home + 1, 8)) + list(range(home))
        fixed = {pivot} if reserve else set(range(7)) - {pivot}
        assert result in away and (t not in fixed or result == away[t])
    assert len(set(sent.values())) == 8
    # A local split can be needlessly expensive. Preserve this negative test.
    ferry = ROOT / "tests/discovery/harbor/LanternFerry.boy"
    local = run(DRIVER, "check", "--explain", "--refine", f"--ideas={IDEAS}", ferry)
    assert "symbols 7; minimal unknown" in local.stderr
    exact = run(DRIVER, "check", "--explain", f"--ideas={IDEAS}", ferry)
    assert "symbols 3; minimal yes" in exact.stderr


def invalid(tmp):
    problem = tmp / "input.boy"
    problem.write_text("early t in 0..2\nlate a in 0..1\nanswer z in 3..5\naccept z == 3+t\n")
    method = tmp / "questions.boy"
    for body in ["refine f = a", "refine f = z", "refine f = can(t,a)",
                 "refine f(i in clash) = can(i,i)", "refine f(b in answer) = can(b,b)",
                 "refine f(i in clash) = all(i in clash, 1)", "refine f = all(t in answer, t)",
                 "refine f = 1\ntry f, f", "refine f = unknown", "given 0", "accept 1"]:
        method.write_text(body + "\ntry f\n")
        run(DRIVER, "check", f"--ideas={method}", problem, status=2)
    method.write_text("refine useless = 0\ntry useless\n")
    opts = (f"--ideas={method}", problem)
    run(DRIVER, "check", "--refine", *opts, status=4)
    run(DRIVER, "check", *opts)
    method.write_text("refine f(a in answer) = all(t in clash, can(t, a))\ntry f\n")
    run(DRIVER, "check", "--refine", *opts)
    run(DRIVER, "derive", *opts, status=2)
    method.write_text("refine f = 1 / 0\ntry f\n")
    run(DRIVER, "check", "--refine", *opts, status=4)
    problem.write_text("early x in 0..1\nlate l in 0..2000\nanswer z in 0..1\naccept x == z\n")
    method.write_text("refine f = all(u in clash, all(v in clash, v == v))\ntry f\n")
    r = run(DRIVER, "check", "--explain", "--refine", *opts, status=4)
    assert "work limit reached" in r.stderr


with TemporaryDirectory() as directory:
    plans(Path(directory))
    invalid(Path(directory))
