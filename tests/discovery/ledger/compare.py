"""Transfer in both directions under the same method, including a deletion control."""
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT = Path(__file__).resolve().parent
DRIVER = Path(sys.argv[1]).resolve()
CHOOSE = f"--ideas={ROOT.parents[2] / 'stdlib/methods/reconsider.boy'}"
OLD, NEW = ROOT / "before.boy", ROOT / "after.boy"


def invoke(*args, code=0):
    start = perf_counter()
    result = subprocess.run(args, capture_output=True, text=True, timeout=45)
    elapsed = (perf_counter() - start) * 1000
    if result.returncode != code:
        raise AssertionError((args[:4], result.returncode, result.stderr))
    return result.stdout, result.stderr, elapsed


def learn(tmp, file):
    prior = tmp / file.name
    declaration, _, elapsed = invoke(DRIVER, "derive", file)
    prior.write_text(declaration)
    print(f"{file.name}: derive {elapsed:.2f} ms, {len(declaration.encode())} bytes")
    return prior


def compare(tmp):
    old, new = learn(tmp, OLD), learn(tmp, NEW)
    trial = f"--prior={old}"
    assert "probe r5 = a + p + b + q" in old.read_text().splitlines()
    assert invoke(DRIVER, "run", f"--ideas={old}", OLD, "--", "S", "XS")[0] == "17\n17\n"
    _, failure, _ = invoke(DRIVER, "check", f"--ideas={old}", NEW, code=3)
    assert "99 vs 33" in failure
    print(failure.splitlines()[-1])
    _, reverse, _ = invoke(DRIVER, "build", tmp / "before", "--explain",
                           CHOOSE, f"--prior={new}", OLD)
    assert "kept memory (), score (6, 3, 43, 0)" in reverse
    assert reverse.count("trial (") == 32
    deleted = tmp / "deleted.boy"
    # Keep the declaration, take only this question out of the proposed seed.
    deleted.write_text(old.read_text().replace(" + r5\n", "\n"))
    builds = [("empty", (), "verified 15 registers, 7 divided rows"),
              ("all", (trial,), "verified 19 registers, 16 divided rows"),
              ("vary", (CHOOSE, trial), "kept memory (5,), score (15, 5, 152, 1)"),
              ("deleted", (CHOOSE, f"--prior={deleted}"), "kept memory (), score (15, 7, 154, 0)")]
    for name, opts, evidence in builds:
        _, log, ms = invoke(DRIVER, "build", tmp / name, "--explain", *opts, NEW)
        assert evidence in log, log
        if name == "vary":
            assert log.count("trial (") == 14
            assert "trial (): {'registers': 15, 'terms': 154, 'divisions': 7" in log
            assert "'registers': 19, 'terms': 210, 'divisions': 16, 'borrowed': 6" in log
        print(f"{name}: {evidence}, build {ms:.2f} ms")
    # Pay for the experiment once. Reloading its source still checks the proof.
    result, _, research = invoke(DRIVER, "derive", CHOOSE, trial, NEW)
    retained = tmp / "retained.boy"
    retained.write_text(result)
    _, replay, cost = invoke(DRIVER, "build", tmp / "retained", "--explain",
                             f"--ideas={retained}", NEW)
    assert "verified 15 registers, 5 divided rows" in replay
    print(f"save {len(result.encode())} bytes, derive {research:.2f} ms, rebuild {cost:.2f} ms")
    builds.append(("retained", (), ""))
    words = [w * 384 for w in ("PRSX", "SSPX", "RSPR", "XPRS")]
    timings = {name: [] for name, _, _ in builds}
    reference = None
    for step in range(10):
        offset = step % len(builds)
        for name, _, _ in builds[offset:] + builds[:offset]:
            data, _, ms = invoke(tmp / name, *words)
            if reference is None:
                reference = data
            assert data == reference and len(data.splitlines()) == len(words)
            timings[name].append(ms)
    for name, _, _ in builds:
        print(f"{name}: four long words {median(timings[name]):.2f} ms")
        (tmp / name).replace(tmp / "after")
        print(invoke(sys.executable, "-B", ROOT / "judge.py", tmp)[0], end="")


with TemporaryDirectory() as work:
    compare(Path(work))
