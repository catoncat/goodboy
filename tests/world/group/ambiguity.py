"""Check two failures of exact forecasts from unoriented neighborhoods."""
from pathlib import Path
import os
import sys
import subprocess
import tempfile

group = Path("tests/world/group")
opening = (group / "opening.in").read_text().splitlines()[:7]
n = 40


def distance(i, j):
    return min((j - i) % n, (i - j) % n)


def profile(block, i):
    # A self bit and the nearest other distance determine both polarities
    # of every test in groups.boy. Count every holder as an extra check.
    own = "".join(col[i] for col in block[:6])
    shells = [sorted(distance(i, j) for j, bit in enumerate(col)
                     if bit == "1" and j != i) for col in block[:6]]
    return own, shells


def compare(a, b, i, radius, joint=False):
    own, shells = profile(a, i)
    assert (own, shells) == profile(b, i)
    rows_a, rows_b = list(zip(*a[:6])), list(zip(*b[:6]))
    changed = [j for j in range(n) if rows_a[j] != rows_b[j]]
    assert len(changed) == 2 and all(distance(i, j) == radius for j in changed)
    if joint:
        # Even the complete six-bit rows at each distance are a permutation.
        def rings(rows):
            return sorted((distance(i, j), row) for j, row in enumerate(rows))
        assert rings(rows_a) == rings(rows_b)
        assert a[6].count("1") == b[6].count("1")
    assert (a[6][i], b[6][i]) == ("0", "1")
    print(f"actor {i}: self {own}, nearest {[s[0] for s in shells]}, "
          f"changed {changed} at distance {radius}, joint check {joint}")
    print(f"  day 96 skill 0 -> 1, town totals {a[6].count('1')} -> {b[6].count('1')}")


if not __debug__:
    sys.exit("enable assertions")
driver = sys.argv[1] if len(sys.argv) > 1 else "build/goodboy"
with tempfile.TemporaryDirectory() as tmp:
    env = dict(os.environ, TMPDIR=tmp, TMP=tmp, TEMP=tmp, CLANG_MODULE_CACHE_PATH=tmp)
    trial, control = Path(tmp) / "trial", Path(tmp) / "control"
    for exe, source in [(trial, "trial.boy"), (control, "delta.boy")]:
        subprocess.run([driver, "build", exe, "examples/delta.boy", group / source],
                       env=env, check=True, timeout=20)

    def run(*args):
        return subprocess.check_output(args, env=env, text=True, timeout=8).splitlines()

    def observe(dst):
        fields = list(opening[1])
        if dst:
            assert fields[0] == "1" and fields[dst] == "0"
            fields[0], fields[dst] = "0", "1"
        args = ["1", "0", str(dst)] if dst else []
        block = run(trial, opening[1], *args)
        assert block == run(control, "".join(fields))
        assert block[:6] == [opening[0], "".join(fields), *opening[2:6]]
        assert len(block) == 7 and len(block[6]) == n and set(block[6]) <= {"0", "1"}
        return block

    original = observe(0)
    assert original == opening
    compare(original, observe(34), 17, 17)
    compare(observe(18), observe(6), 32, 14, joint=True)
    print("4 layouts, 8 native rollouts, all trial and control outputs identical per layout.")
