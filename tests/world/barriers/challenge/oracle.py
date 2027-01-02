"""Check native claims against every legal continuation, including the empty one."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
START = (2, 0, 0, 1, 0)  # closed pairs, inlet, return, captive pitch, seam
NAMES = [cell for i in range(2) for cell in
         (f"folds({i})", f"slack({i})", f"stop({i})", f"seam({i},0)", f"seam({i},1)")]

def moves(state, rules):
    pairs, left, right, pin, done = state
    if pairs:
        yield "inlet", (pairs - 1, left + 2, right, pin, done)
        yield "return", (pairs - 1, left, right + 2, pin, done)
    if pin and "Unlock" in rules:
        yield "release", (pairs, left + 1, right, 0, done)
    if right >= 4 and "Recoil" in rules:
        yield "rebound", (pairs, left + 1, right - 1, pin, done)
    for need in ([2, 3] if "LowJaw" in rules else [3]):
        if left >= 2 and right >= need:
            yield f"join{need}", (pairs, left - 2, right - need, pin, done + 1)

def reach(start, rules, cap=None):
    queue, paths = [start], {start: ()}
    for here in queue:
        for action, there in moves(here, rules):
            if there not in paths and (cap is None or there[2] <= cap):
                paths[there] = paths[here] + (action,)
                queue.append(there)
    return paths

def cells(state):
    pairs, left, right, pin, done = state
    return (pairs, left, pin, 0, done, 0, right, 0, 0, 0)

def native(driver, rules, base):
    src = (HERE / "belt.boy").read_text()
    for rule in rules - {"stock"}:
        assert src.count("// " + rule) == 1
        src = src.replace("// " + rule, rule)
    if "--refine" in sys.argv:
        src = src.replace("stays_zero(b, ", "prove(b, ")
        src += "\nfn prove(b:Barriers, c:u32) -> bool { return refine_zero(b,c,16384u).proved; }\n"
    if "--unit" in sys.argv:
        src = src.replace("barriers(a)", "barrier_analyze(a, 0u, true)")
    if base:
        src = src.split("// BEGIN QUERY")[0] + src.split("// END QUERY")[1]
        assert "barriers(" not in src and "stays_zero(" not in src
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "case.boy").write_text(src)
        return subprocess.check_output([driver, "run", "case.boy"], cwd=tmp, text=True,
                                       env=dict(os.environ, TMPDIR=tmp), timeout=45).splitlines()

def main(driver, base):
    errors, proved, possible = [], 0, 0
    for line in (HERE / "expectations.in").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        name, count, tick = line.split()
        rules = set(name.split("+"))
        paths = reach(START, rules)
        finish = min((len(p) for s, p in paths.items() if s[-1]), default=0)
        assert (len(paths), finish) == (int(count), int(tick)), name
        if name == "Unlock+Recoil":
            assert finish and not any(s[-1] for s in reach(START, rules, cap=3))
        rows = native(driver, rules, base)
        assert len(rows) == finish + 1, (name, rows)
        previous = START
        for t, row in enumerate(rows):
            raw, _, bits = row.partition(" ")
            allowed = {s for _, s in moves(previous, rules)} if t else {START}
            snapshots = {cells(s): s for s in allowed}
            assert tuple(map(int, raw)) in snapshots, (name, t, row)
            previous = snapshots[tuple(map(int, raw))]
            assert previous[-1] == (0 < t == finish), (name, t, row)
            assert len(bits) == (0 if base else len(NAMES)) and set(bits) <= set("01"), row
            if not base and not t:
                verdict = "proved zero" if bits[4] == "1" else "unknown"
                print(f"{name} seam(0,1): {verdict}, reachable={bool(finish)}")
            future = reach(previous, rules)
            for idx, bit in enumerate(bits):
                witness = next((p for s, p in future.items() if cells(s)[idx]), None)
                possible += witness is None
                proved += bit == "1"
                if bit == "1" and witness is not None:
                    errors.append(f"{name} tick {t} {NAMES[idx]} reachable via {witness}")
    if errors:
        raise SystemExit("\n".join(errors))
    if not base:
        minimum = 75 if "--refine" in sys.argv else 68 if "--unit" in sys.argv else 72
        assert possible == 81 and proved >= minimum
    print("Base checks passed" if base else f"Sound claims: {proved}/{possible} permanent zeros")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2:] == ["--base"])
