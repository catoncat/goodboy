"""Exhaust legal optical histories before compiling either native fixture."""
import argparse
import os
import re
import subprocess
import tempfile
from itertools import product
from pathlib import Path

ROWS = range(4)
FIELDS = "pulse exposure spectrum thumbnail beam echo fringe".split()
CELLS = [cell for i in ROWS for cell in
         ([(f, i) for f in FIELDS] + [("sightline", i, j) for j in ROWS])]
CASES = ["".join(d) for d in product("01234", repeat=3)]
MARKER = "// BARRIER_PROBE"


def initial(case):
    return tuple(sorted((f, i) for f, i in zip(("pulse", "beam", "echo"), map(int, case))
                        if i != 4))


def moves(state):
    # Each tuple is one physical item. Two equal items can occupy the same cell.
    for k, (kind, i, *_) in enumerate(state):
        rest = state[:k] + state[k + 1:]
        if kind == "pulse":
            for camera in ((i - 1) % 4, (i + 1) % 4):
                yield rest + (("thumbnail", camera),)
                yield rest + (("exposure", camera), ("sightline", camera, i))
        elif kind == "exposure":
            yield rest + (("spectrum", i),)
        elif kind == "echo":
            yield rest + (("beam", i),)
        elif kind == "beam":
            for receiver in ((i - 1) % 4, (i + 1) % 4):
                yield rest + (("echo", receiver),)
            if ("echo", i) in rest:
                j = rest.index(("echo", i))
                yield rest[:j] + rest[j + 1:] + (("fringe", i),)


def explore(case):
    todo = [initial(case)]
    seen = set(todo)
    while todo:
        for result in moves(todo.pop()):
            state = tuple(sorted(result))
            if state not in seen:
                seen.add(state)
                todo.append(state)
    assert len(seen) <= 280
    possible = {cell for state in seen for cell in state}
    # Cross-check the graph against the predictions in README.md.
    p, x, y = map(int, case)
    expected = set()
    if p < 4:
        expected.add(("pulse", p))
        for i in ROWS:
            if (i - p) % 2:
                expected.add(("sightline", i, p))
                expected.update((f, i) for f in ("exposure", "spectrum", "thumbnail"))
    if min(x, y) < 4:
        expected.update((f, i) for i in ROWS for f in ("beam", "echo"))
    if max(x, y) < 4:
        expected.update(("fringe", i) for i in ROWS)
    assert possible == expected, (case, possible ^ expected)
    return seen, possible


def source(probe, reorder):
    text = Path(__file__).with_name("optics.boy").read_text()
    assert text.count(MARKER) == 1
    if probe:
        locators = [f"{f}(i)" for f in FIELDS]
        locators += [f"sightline(i, {j}u)" for j in ROWS]
        code = ["let b = barriers(a);", "    each i in 4u {"]
        code += [f'        write(" " + show(u32(stays_zero(b, {loc}))));' for loc in locators]
        text = text.replace(MARKER, "\n".join(code + ["    }"]))
    if reorder:
        lines = text.splitlines()
        for first, last in [("    shared pulse;", "    private fringe;"),
                            ("        Resolve:", "        Capture:")]:
            lo, hi = [next(i for i, line in enumerate(lines) if line.startswith(prefix))
                      for prefix in (first, last)]
            lines[lo:hi + 1] = reversed(lines[lo:hi + 1])
        names = FIELDS + ["sightline"]
        labels = "Resolve Develop Scatter Focus Glimpse Capture".split()
        rename = {name: f"port{n}" for n, name in enumerate(names)}
        rename.update({label: f"Action{n}" for n, label in enumerate(labels)})
        text = re.sub(r"\b\w+\b", lambda m: rename.get(m[0], m[0]), "\n".join(lines) + "\n")
    return text


def check(case, line, graph, probe):
    states, possible = graph
    tag, *data = line.split()
    size = len(CELLS)
    assert tag == case and len(data) == (3 + probe) * size, (case, line)
    values = list(map(int, data))
    claims = set()
    if probe:
        flags, values = values[:size], values[size:]
        assert set(flags) <= {0, 1}, (case, flags)
        claims = {cell for cell, flag in zip(CELLS, flags) if flag}
        assert not claims & possible, (case, "false impossibility", claims & possible)
    snapshots = []
    for offset in range(0, len(values), size):
        counts = values[offset:offset + size]
        assert min(counts) >= 0 and sum(counts) <= 4, (case, counts)
        state = tuple(sorted(c for c, n in zip(CELLS, counts) for _ in range(n)))
        assert state in states, (case, "unexpected state", state)
        snapshots.append(state)
    assert snapshots[0] == initial(case), (case, snapshots[0])
    if case[0] != "4" and case[1:] == "44":
        # Falsify the shortcut "zero throughout the observed run implies impossible".
        unseen = possible.difference(*snapshots)
        assert sum(c[0] == "thumbnail" for c in unseen) == 2, (case, unseen)
        assert any(c[0] == "exposure" for c in snapshots[1]), case
        assert any(c[0] == "spectrum" for c in snapshots[2]), case
    return len(claims)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler", type=Path)
    parser.add_argument("--baseline", action="store_true", help="omit the native barrier query")
    parser.add_argument("--single", action="store_true", help="ignore combined resource bounds")
    args = parser.parse_args()
    graphs = {case: explore(case) for case in CASES}
    zeros = sum(len(CELLS) - len(possible) for _, possible in graphs.values())
    print(f"{len(graphs)} snapshots, {sum(len(g[0]) for g in graphs.values())} states, "
          f"{zeros} invariant zeros in {len(CASES) * len(CELLS)} cells", flush=True)
    probe = not args.baseline
    with tempfile.TemporaryDirectory(prefix="gb-optics-") as tmp:
        env = dict(os.environ, TMPDIR=tmp, CLANG_MODULE_CACHE_PATH=tmp + "/modules",
                   PYTHONDONTWRITEBYTECODE="1")
        for name in ("original", "reordered"):
            binary = Path(tmp) / name
            src = binary.with_suffix(".boy")
            code = source(probe, name == "reordered")
            if args.single:
                code = code.replace("barriers(a)", "barrier_analyze(a, 0u, false)")
            src.write_text(code)
            subprocess.run([args.compiler.resolve(), "release", binary, src], env=env, check=True)
            proved = 0
            for start in range(0, len(CASES), 16):
                batch = CASES[start:start + 16]
                output = subprocess.check_output([binary, *batch], text=True, env=env)
                lines = output.splitlines()
                assert len(lines) == len(batch), (name, batch, len(lines))
                for case, line in zip(batch, lines):
                    proved += check(case, line, graphs[case], probe)
            result = f"{proved}/{zeros} proved, no false claims" if probe else "baseline"
            if probe:
                assert proved == (3160 if args.single else 3320), (name, result)
            print(f"{name} passed ({result})")


if __name__ == "__main__":
    main()
