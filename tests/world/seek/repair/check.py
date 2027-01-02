"""Run with python3 -B check.py GOODBOY. Check all tickets, stock levels and initial ticks."""
import os
import re
import subprocess
import sys
import tempfile
from fractions import Fraction
from itertools import product
from pathlib import Path

compiler = Path(sys.argv[1]).resolve()
os.chdir(Path(__file__).resolve().parent)
policies = ("seek", "hand", "plain")
samples = {s: (base, edit) for s, base, edit in
           (row.split() for row in Path("cases.in").read_text().splitlines())}
inputs = ["".join(map(str, row)) for row in
          product(range(4), range(2), *[range(3)] * 4, range(1, 10))]
assert set(samples) <= set(inputs)


def routes(state, order, worth):
    # Enumerate complete service paths, preserving the first witness on ties.
    flat, kit, fitted, fixed, loan, lent, *stock = state
    if flat:
        for i in order:
            if stock[i]:
                rest = stock.copy()
                rest[i] -= 1
                after = (0, 1, 0, 0, loan, 0, *rest)
                for value, path in routes(after, order, worth):
                    yield value, [(1, after)] + path
        if loan:
            yield 1, [(4, (0, 0, 0, 0, 0, 1, *stock))]
    if kit:
        for i in order:
            if stock[2 + i]:
                rest = stock.copy()
                rest[2 + i] -= 1
                after = (0, 0, 1, 0, loan, 0, *rest)
                for value, path in routes(after, order, worth):
                    yield value, [(2, after)] + path
    if fitted:
        yield worth, [(3, (0, 0, 0, 1, loan, 0, *stock))]


def oracle(s, worth):
    stage, loan, a, b, c, d, start = map(int, s)
    state = (int(stage == 1), int(stage == 2), int(stage == 3), 0, loan, 0, a, b, c, d)
    rows = []
    for tick in range(start, start + 4):
        order = (1, 0) if tick % 2 else (0, 1)
        choices = routes(state, order, worth)
        best = max(choices, key=lambda p: (Fraction(p[0], len(p[1])), -len(p[1])),
                   default=None)
        rule, state = best[1][0] if best else (0, state)
        rows.append(" ".join(map(str, (rule, *state))))
    if s in samples:
        assert "".join(r[0] for r in rows) == samples[s][4 - worth], (s, worth, rows)
    return rows


def source(name, worth):
    code = Path(name + ".boy").read_text()
    if worth == 4:
        return code
    if name == "plain":
        # A loan now wins the opening tie. Move its guard ahead of sourcing.
        i = code.index("    if (stage")
        j = code.index("    if stage == 1u")
        k = code.index("    return 0u;", j)
        return code[:i] + code[j:k] + code[i:j] + code[k:]
    old, new = ("worth 4u", "worth 3u") if name == "seek" else ("priority 0u", "priority 2u")
    assert code.count(old) == 1
    return code.replace(old, new)


def verify(folder, name, worth, expected, ablate=False):
    code = source(name, worth)
    if ablate:
        guard = " && bays[1u] + bays[2u] > 0u"
        assert code.count(guard) == 1
        code = code.replace(guard, "")
        missed = set()
    src = folder / (name + ".boy")
    src.write_text(code)
    files = [src] if name == "plain" else ["desk.boy", src, "main.boy"]
    exe = folder / name
    env = dict(os.environ, TMPDIR=str(folder), CLANG_MODULE_CACHE_PATH=str(folder))
    subprocess.run([compiler, "release", exe, *files], env=env, check=True)
    for start in range(0, len(inputs), 96):
        batch = inputs[start:start + 96]
        run = subprocess.run([exe], input="".join(s + "\n" for s in batch),
                             text=True, capture_output=True, env=env)
        lines = run.stdout.splitlines()
        for j, s in enumerate(batch):
            actual = lines[j * 4:j * 4 + 4]
            if ablate and actual != expected[s] and not run.returncode and len(lines) == len(batch) * 4:
                missed.add(s)
                if s == "1101001":
                    print("Without bay check", s, "expected", expected[s][0], "got", actual[0])
                continue
            if actual != expected[s] or (j == len(batch) - 1 and
                                         (run.returncode or len(lines) != len(batch) * 4)):
                failure = (f"{name} worth={worth} input={s} exit={run.returncode}\n"
                           f"expected {expected[s]}\nactual {actual}\n{run.stderr[:300]}")
                raise AssertionError(failure)
    if ablate:
        assert missed == {s for s in inputs if s[0] == "1" and s[2:4] != "00" and s[4:6] == "00"}
        print(f"Removed {size(guard)[0]} tokens / {size(guard)[1]} bytes from guards, "
              f"{len(missed)} incorrect traces at worth={worth}")


def size(code):
    # Goodboy lexical tokens for the source subset used here, no EOF.
    words = re.findall(r'"(?:[^"\\]|\\.)*"|\w+|->|[!<>=]=|&&|\|\||\S', code)
    return len(words), len(code.encode())


def measure():
    desk = Path("desk.boy").read_text()
    main = Path("main.boy").read_text()
    diagnostics = main[main.index("        let stats"):main.index("        var rule")]
    diagnostics += next(line for line in main.splitlines(True) if "if world_actor" in line)
    print("Source                tokens  bytes")
    for label, text in [("shared schema", desk), ("shared host", main)]:
        print(f"{label:21} {size(text)[0]:6} {size(text)[1]:6}")
    print(f"  of which tick checks{size(diagnostics)[0]:6} {size(diagnostics)[1]:6}")
    for name in policies:
        code = source(name, 4)
        units = {"policy": code, "with schema": desk + code, "complete": desk + code + main}
        if name == "plain":
            units = {"policy": code.split("\nfn main()")[0], "complete": code}
        for label, text in units.items():
            print(f"{name + ' ' + label:21} {size(text)[0]:6} {size(text)[1]:6}")
        assert size(code) == size(source(name, 3))
    for unit, extra in [("policy", ""), ("complete", desk + main)]:
        hand, seek = (size(source(name, 4) + extra) for name in ("hand", "seek"))
        print(f"Saved vs guards ({unit})", ", ".join(
            f"{h - s} {label} ({100 * (h - s) / h:.1f}%)"
            for h, s, label in zip(hand, seek, ("tokens", "bytes"))))


measure()
with tempfile.TemporaryDirectory() as tmp:
    opening = {}
    for worth in (4, 3):
        expected = {s: oracle(s, worth) for s in inputs}
        for name in policies:
            verify(Path(tmp), name, worth, expected)
        if worth == 4:
            verify(Path(tmp), "hand", worth, expected, ablate=True)
        opening[worth] = [expected[s][0] for s in inputs]
        print(f"PASS worth={worth} per policy: {len(inputs)} inputs, "
              f"{len(inputs) - len(samples)} outside fixtures, {4 * len(inputs)} ticks")
    switched = sum(x != y for x, y in zip(*opening.values()))
    assert switched == 576
    print("Changed opening decisions", switched)
