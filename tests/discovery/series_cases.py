"""Exercise native binaries, certificates, repairs and failed hypotheses."""
import itertools
import subprocess
import sys
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

from compass.judge import oracle as compass
from jig.judge import oracle as jig

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parents[1] / "examples"
METHODS = HERE.parents[1] / "stdlib/methods"
DRIVER = Path(sys.argv[1]).resolve()


def run(*args, code=0):
    result = subprocess.run(args, capture_output=True, text=True, timeout=20)
    if result.returncode != code:
        raise AssertionError((args[:7], code, result.returncode, result.stderr))
    return result


def walks(word, horizontal=False):
    # Walk selected instructions with a heading. Never rotate old steps.
    result = 0
    for keep in itertools.product((0, 1), repeat=len(word)):
        x = y = dy = 0
        dx = 1
        for yes, token in zip(keep, word):
            if yes and token == "L":
                dx, dy = -dy, dx
            elif yes:
                x, y = x+dx, y+dy
        result += x if horizontal else x*x + y*y
    return result


@lru_cache(None)
def decorations(word):
    # Choose the first block's end and both marked positions directly.
    return sum((1 if end == len(word) else decorations(word[end:]))
               for end in range(2, len(word)+1)
               for i, j in itertools.combinations(range(end), 2)
               if word[i] == "A" and word[j] == "B")


def words(letters, depth):
    return ["".join(p) for n in range(depth+1)
            for p in itertools.product(letters, repeat=n)]


def minor(oracle, small):
    # A d-register linear solver factors [f(u+v)] through dimension d.
    # Exhibit a nonsingular square submatrix using only oracle values.
    pivots, prefixes, det = {}, [], Fraction(1)
    for u in small:
        row = [Fraction(oracle[u+v]) for v in small]
        for j, old in pivots.items():
            row = [a - row[j]*b for a, b in zip(row, old)]
        if any(row):
            j = next(i for i, x in enumerate(row) if x)
            prefixes.append(u)
            det *= row[j]
            pivots[j] = [x / row[j] for x in row]
    print("  minor", prefixes, [small[j] for j in pivots], "det", det)
    return len(pivots)


def examples(tmp, name, tokens, oracle, widths):
    source = EXAMPLES / f"{name}.boy"
    table = {w: oracle(w) for w in words(tokens, 8)}
    assert minor(table, words(tokens, 3)) == widths[0]
    long = []
    for method, width in zip(("count", "mend", "atoms"), widths):
        exe = tmp / f"{name}-{method}"
        result = run(DRIVER, "build", exe, "--explain",
                     f"--ideas={METHODS / (method + '.boy')}", source)
        assert f"verified {width} registers" in result.stderr
        if name == "drift" and method != "atoms":
            assert f"{int(method == 'mend')} divided rows" in result.stderr
        got = list(map(int, run(exe, *table).stdout.split()))
        assert got == list(table.values()), (name, method)
        long.append(run(exe, tokens * 2048).stdout)
        run(exe, "?", code=2)
        run(exe, tokens[0]*4097, code=2)
    assert len(set(long)) == 1
    assert "collision:" in run(DRIVER, "check", f"--ideas={METHODS / 'doubt.boy'}",
                                source, code=3).stderr
    print(f"{name}: {len(table)} words and length 4096, widths {widths}")


def changes(tmp, suite, old, new, sizes, witness):
    oracle, alphabet = (compass, "HQS") if suite == "compass" else (jig, "AUTH")
    small = words(alphabet, 3)
    for changed, width in enumerate(sizes):
        argument = changed + 1 if suite == "compass" else bool(changed)
        table = {w: oracle(w, argument) for w in words(alphabet, 6)}
        assert minor(table, small) == width
    directory = HERE / suite
    before, after = [directory / f"{x}.boy" for x in (old, new)]
    saved = tmp / "saved.boy"
    learned = run(DRIVER, "derive", "--explain", before)
    assert f"verified {sizes[0]} registers" in learned.stderr
    saved.write_text(learned.stdout)
    run(DRIVER, "build", tmp / old, f"--ideas={saved}", before)
    failed = run(DRIVER, "check", f"--ideas={saved}", after, code=3)
    assert witness in failed.stderr, failed.stderr
    print(failed.stderr.splitlines()[-1])
    cold = run(DRIVER, "build", tmp / new, "--explain", after)
    hot = run(DRIVER, "build", tmp / "hot", "--explain", f"--prior={saved}", after)
    for result in (cold, hot):
        assert f"verified {sizes[1]} registers" in result.stderr
    choose = f"--ideas={METHODS / 'reconsider.boy'}"
    decision = run(DRIVER, "build", tmp / "chosen", "--explain", choose,
                   f"--prior={saved}", after).stderr
    if suite == "compass":
        assert "kept memory (2,), score (6, 0, 31, 1)" in decision, decision
        assert "4 divided rows" in cold.stderr and "0 divided rows" in hot.stderr
        other = run(DRIVER, "build", tmp / "alternative", "--explain",
                    f"--ideas={directory / 'lookahead.boy'}", after)
        assert "6 registers, 3 divided rows" in other.stderr
        # Remove the one useful question from the old representation.
        fewer = tmp / "fewer.boy"
        fewer.write_text(learned.stdout.replace(" + r2", ""))
        erased = run(DRIVER, "check", "--explain", choose, f"--prior={fewer}", after)
        assert "kept memory (), score (6, 4, 30, 0)" in erased.stderr
        # Reverse the change. Carrying all six questions now hurts.
        reverse = tmp / "reverse.boy"
        reverse.write_text(run(DRIVER, "derive", after).stdout)
        prior = f"--prior={reverse}"
        assert "verified 6 registers" in run(DRIVER, "check", "--explain", prior, before).stderr
        trace = run(DRIVER, "check", "--explain", choose, prior, before).stderr
        assert "kept memory (), score (3, 0, 13, 0)" in trace
    judge = [sys.executable, "-B", directory / "judge.py", tmp]
    for choice in [new, "hot", "chosen"] + (["alternative"] if suite == "compass" else []):
        if choice != new:
            (tmp / choice).replace(tmp / new)
        print(choice, run(*judge).stdout.strip())


def boundaries(tmp):
    source, tactic = tmp / "edge.boy", tmp / "method.boy"
    source.write_text("start x=0\nA: x\nread x\n")
    tactic.write_text("seed = empty\ngrow = empty\n")
    # Zero on every reachable world. A failed unrestricted identity is inconclusive.
    r = run(DRIVER, "check", f"--ideas={tactic}", source, code=4)
    assert "No short reachable collision" in r.stderr
    tactic.write_text("seed = answer\ngrow = bank" + " | pull"*30 + " | first\n")
    source.write_text("start x=0\nA: x\nB: x\nread x\n")
    run(DRIVER, "check", f"--ideas={tactic}", source, code=4)
    source.write_text("start x=2\nA: " + "*".join(["x"]*32) + "\nread x\n")
    run(DRIVER, "check", f"--ideas={METHODS / 'doubt.boy'}", source, code=4)
    source.write_text("start K=1, \u212a=2\nA: K,K\nread K\n")
    run(DRIVER, "check", source, code=2)
    source.write_text("start x=0\nA: x+1\nread 0\n")
    assert run(DRIVER, "run", source, "--", "", "AA").stdout == "0\n0\n"
    source.write_text("start x=1,y=0\nA:y,-x\nread 46341*x+y\n")
    for command in ("check", "derive", "emit"):
        assert not run(DRIVER, command, source, code=4).stdout
    run(DRIVER, "check", f"--ideas={METHODS / 'atoms.boy'}", source)
    source.write_text(f"start x=0,t=1\nA:1,{1<<4095}\nread t*(x*x*x-x+x*x-1)\n")
    tactic.write_text(run(DRIVER, "derive", source).stdout)
    run(DRIVER, "check", f"--ideas={tactic}", source)
    source.write_text("start x=0,y=1,z=2\nA:x,y+1," + "*".join(["z"]*16) + "\nB:y,y,z\nread x\n")
    run(DRIVER, "check", f"--ideas={METHODS / 'doubt.boy'}", source, code=3)
    source.write_text("start x=-1\nA: x*3\nread x\n")
    assert int(run(DRIVER, "run", source, "--", "A"*1024).stdout) == -(3**1024)


with TemporaryDirectory() as work:
    tmp = Path(work)
    examples(tmp, "drift", "FL", walks, (4, 4, 11))
    examples(tmp, "garland", "AB", decorations, (3, 3, 3))
    u, v = "FLLLL", "LFLLL"
    assert walks(u) == walks(v) == 16 and walks(u[::-1], True) == walks(v[::-1], True)
    failure = run(DRIVER, "check", f"--ideas={METHODS / 'horizontal.boy'}",
                  EXAMPLES / "drift.boy", code=3)
    assert "120 vs 112" in failure.stderr
    assert (walks(u+"LF"), walks(v+"LF")) == (120, 112)
    n = 4096
    assert int(run(tmp / "drift-count", "F"*n).stdout) == n*(n+1)*2**(n-2)
    assert int(run(tmp / "garland-count", "A"*2048+"B"*2048).stdout) == 2048**2
    changes(tmp, "compass", "compass", "longsouth", (3, 6), "90 vs 114")
    changes(tmp, "jig", "jig", "retrofit", (3, 5), "88 vs 64")
    boundaries(tmp)
    print("PASS: methods, replay, repairs, diagnostics and limits")
