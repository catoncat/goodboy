"""Independent eight-column stage model and black-box program checks."""
from functools import lru_cache
import os
from pathlib import Path
import subprocess
import sys
import tempfile

# Columns are faces 0..3 on a CW motor, then faces 0..3 on a CCW motor.
START = frozenset(range(8))
HOME = {0, 4}
JOG = (1, 2, 3, 0, 7, 4, 5, 6)
QUIET = (None,) * 8
# Protocol line, beats, successor column, response from the original column.
ACTIONS = (
    ("ask rim",    1, tuple(range(8)),          ("white", "black") * 4),
    ("ask strobe", 2, JOG,                      ("cw",) * 4 + ("ccw",) * 4),
    ("do turn",    1, JOG,                      QUIET),
    ("do pawl",    1, (0, 1, 2, 0, 4, 5, 6, 4), QUIET),
)
NEVER = float("inf")


@lru_cache(None)
def optimum(worlds, covered, wide, left):
    """Minimize questions over the worst reply, including non-splitting reads."""
    if worlds <= HOME:
        return 0, None
    best = (NEVER, None)
    for i, (line, cost, after, reply) in enumerate(ACTIONS):
        if cost > left or (covered and (i == 0 or (i == 1 and wide))):
            continue
        groups = {}
        for w in worlds:
            groups.setdefault(reply[w], set()).add(after[w])
        worst = max(optimum(frozenset(g), covered or i == 3, wide, left - cost)[0]
                    for g in groups.values())
        count = worst + int(line.startswith("ask "))
        if count < best[0]:  # Enumeration order breaks ties.
            best = count, i
    return best


def compare(exe, inputs, expected, code, start):
    p = subprocess.run([exe], input=inputs, text=True, capture_output=True, timeout=5)
    if p.returncode != code or p.stdout != expected:
        raise AssertionError(
            f"{exe.name} start={start} input={inputs!r}\n"
            f"expected exit {code}, {expected!r}\n"
            f"got exit {p.returncode}, {p.stdout!r}, stderr={p.stderr!r}")


def play(exe, wide, beats, start):
    worlds, current, covered, left = START, start, False, beats
    inputs = transcript = ""
    while not worlds <= HOME:
        _, i = optimum(worlds, covered, wide, left)
        line, cost, after, reply = ACTIONS[i]
        transcript += line + "\n"
        answer = reply[current]
        if answer is not None:
            # Try EOF and a reply that belongs to the other instrument.
            wrong = "cw" if i == 0 else "white"
            compare(exe, inputs, transcript, 2, start)
            compare(exe, inputs + wrong + "\n", transcript, 2, start)
            inputs += answer + "\n"
        worlds = frozenset(after[w] for w in worlds if reply[w] == answer)
        current = after[current]
        covered = covered or i == 3
        left -= cost
    if current not in HOME or left < 0:
        raise AssertionError((exe.name, start, current, left))
    compare(exe, inputs, transcript + "done\n", 0, start)
    return inputs.count("\n"), beats - left


def check(tool, folder, cover, beats, expected):
    wide = cover == "wide"
    name = f"{cover}-{beats}"
    count = optimum(START, False, wide, beats)[0]
    if count != expected:
        raise AssertionError(f"{name} predicted {expected}, independent minimum {count}")
    source = Path(__file__).with_name("moon.boy")
    plan, exe = folder / (name + ".boy"), folder / name
    p = subprocess.run([tool, "plan", plan, source, "--", str(beats), cover],
                       timeout=60, capture_output=True, text=True)
    status = 3 if count == NEVER else 0
    if p.returncode != status or os.path.lexists(plan) != (status == 0):
        raise AssertionError(f"{name} expected exit {status}, got {p.returncode}, "
                             f"output exists={os.path.lexists(plan)}\n{p.stdout}{p.stderr}")
    if status == 3:
        print(f"{name}: no guarantee, exit 3, no output", flush=True)
        return
    subprocess.run([tool, "release", exe, plan], timeout=60, check=True)
    runs = [play(exe, wide, beats, start) for start in sorted(START)]
    asks = max(a for a, _ in runs)
    elapsed = max(t for _, t in runs)
    if asks != expected:
        raise AssertionError(f"{name} expected {expected} questions, got {asks}")
    print(f"{name}: 8/8, worst asks={asks}, max beats={elapsed}", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix=".moon-", dir=os.getcwd()) as tmp:
        os.environ["TMPDIR"] = tmp
        # Index by the allowed worst-case question count (0, 1, 2).
        for cover, limits in [("narrow", (15, 10, 8)), ("wide", (15, 11, 9))]:
            for beats in sorted({t for limit in limits for t in (limit - 1, limit)}):
                expected = next((k for k, t in enumerate(limits) if beats >= t), NEVER)
                check(sys.argv[1], Path(tmp), cover, beats, expected)
