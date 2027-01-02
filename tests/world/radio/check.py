"""Run the native receiver on paired streams and check every committed tick."""
import os
from pathlib import Path
import random
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
GOODBOY = os.environ.get("GOODBOY", ROOT.parents[2] / "build" / "goodboy")
POLICIES = {"abstain": (0, 0), "periodic": (8, 0), "retry": (8, 1), "always": (1, 0)}


def oracle(stream, gap, retry, rotate):
    # A constant feature cannot improve a one-bucket fit. With at most eight
    # labels a positive score alone implies enough support and a strict majority.
    window, misses = [], []
    errors = resets = 0
    for tick, y in enumerate(map(int, stream), 1):
        ones = window.count(1)
        twos = len(window) - ones
        action = 0
        if len(window) > 1 + 3 * min(ones, twos):
            action = 1 if ones > twos else 2
        block, position = divmod(tick, gap) if gap else (0, 0)
        scheduled = gap > 0 and position == (block % gap if rotate else 0)
        ask = not action or scheduled or (gap > 0 and retry and window[-1] != action)
        if ask:
            miss = action != 0 and action != y
            errors += miss
            misses = (misses + [miss])[-6:]
            window = (window + [y])[-8:]
            if sum(misses) >= 3:
                span = len(misses) - misses.index(True)
                if span < len(window):
                    window = window[-span:]
                    resets += 1
                    misses.clear()
        yield action, int(ask), errors, resets, len(window)


def costs(stream, rows):
    wrong = sum(a != 0 and a != int(y) for y, (a, *_) in zip(stream, rows))
    silent = sum(r[0] == 0 for r in rows)
    return sum(r[1] for r in rows), wrong, silent, rows[-1][2], rows[-1][3]


def check(exe):
    runs = ticks = 0

    def run(stream, gap, retry, rotate=0):
        nonlocal runs, ticks
        cmd = [str(exe), str(gap), str(retry), stream]
        if rotate:
            cmd.append("1")
        result = subprocess.run(cmd, text=True, capture_output=True, timeout=5)
        if result.returncode:
            raise RuntimeError((cmd[1:], result.stderr))
        rows = [tuple(map(int, line.split())) for line in result.stdout.splitlines()]
        assert len(rows) == len(stream), (cmd[1:], len(rows))
        for t, expected in enumerate(oracle(stream, gap, retry, rotate), 1):
            actual = rows[t - 1]
            assert actual == expected, (cmd[1:], t, actual, expected)
        runs += 1
        ticks += len(rows)
        return rows

    stable = "1" * 128
    flip = "1" * 64 + "2" * 64
    pulse = "1" * 64 + "2" * 7 + "1" * 57
    alias = "1" * 64 + ("2" * 7 + "1") * 8
    cases = dict(stable=stable, flip=flip, pulse=pulse, alias=alias)
    traces = {(case, name): run(stream, *policy)
              for case, stream in cases.items() for name, policy in POLICIES.items()}
    assert traces["stable", "abstain"] == traces["flip", "abstain"]
    for name in ("periodic", "retry"):
        assert traces["stable", name] == traces["pulse", name]
        assert traces["stable", name] == traces["alias", name]
        assert costs(alias, traces["alias", name]) == (18, 56, 2, 0, 0)
    assert traces["stable", "periodic"] == traces["stable", "retry"]
    assert [costs(flip, traces["flip", name]) for name in POLICIES] == [
        (2, 64, 2, 0, 0), (18, 24, 2, 3, 1), (20, 10, 2, 3, 1), (128, 3, 2, 3, 1)]
    assert [costs(stable, traces["stable", name])[0] for name in POLICIES] == [2, 18, 18, 128]

    print("# Native radio results\n")
    print("| Stream | Policy | Probes | Wrong | Silent | Witnessed errors | Resets |")
    print("|---|---|---:|---:|---:|---:|---:|")
    for case, stream in cases.items():
        for name in POLICIES:
            print("| " + " | ".join(map(str, (case, name, *costs(stream, traces[case, name])))) + " |")

    print("\n## Rotating the audit phase with retry enabled\n")
    shifted = run(stable, 8, 1, 1)
    assert costs(stable, shifted) == (18, 0, 2, 0, 0)
    # In each block of eight, an audit visits the next position in the block.
    assert [i for i, r in enumerate(shifted, 1) if r[1]][2:] == [
        base + offset for base in (0, 64) for offset in (9, 18, 27, 36, 45, 54, 63, 64)]
    hidden = "1" * 64 + "".join("1" if r[1] else "2" for r in shifted[64:])
    print("| Stream | Probes | Wrong | Silent | Witnessed errors | Resets |")
    print("|---|---:|---:|---:|---:|---:|")
    for name, stream in (("stable", stable), ("flip", flip), ("alias", alias), ("shifted alias", hidden)):
        rows = shifted if name == "stable" else run(stream, 8, 1, 1)
        if name == "shifted alias":
            assert rows == shifted
        if name == "alias":
            assert rows[72][2] == 1 and rows[75][0] == 2
        print("| " + " | ".join(map(str, (name, *costs(stream, rows)))) + " |")

    print("\n## Equal probe cost across all joint phases\n")
    samples = [[], []]
    for old, new in ("12", "21"):
        for start in range(48, 104):
            stream = old * start + new * (128 - start)
            for bucket, policy in zip(samples, ((7, 0), (8, 1))):
                probes, wrong, silent, errors, resets = costs(stream, run(stream, *policy))
                assert (probes, silent, errors, resets) == (20, 2, 3, 1)
                bucket.append(wrong)
    assert all(a > b for a, b in zip(*samples))
    assert [sum(s) for s in samples] == [2016, 728]
    print("| Policy | Streams | Probes each | Min wrong | Mean wrong | Max wrong |")
    print("|---|---:|---:|---:|---:|---:|")
    for label, s in zip(("Periodic every 7", "Retry every 8"), samples):
        print(f"| {label} | {len(s)} | 20 | {min(s)} | {sum(s)/len(s):g} | {max(s)} |")
    print("\n## Permanent switch after a full clean window\n")
    print("| Period | Paired streams | Worst periodic wrong | Worst retry wrong |")
    print("|---:|---:|---:|---:|")
    for k in (1, 2, 3, 4, 8, 13, 24):
        worst = [0, 0]
        for old, new in ("12", "21"):
            for phase in range(k):
                start = 8 * k + phase
                stream = old * start + new * (3 * k + 4)
                for retry in (0, 1):
                    rows = run(stream, k, retry)
                    tail = rows[start:]
                    wrong = k - phase + (2 if retry else 2 * k)
                    assert "".join(str(r[0]) for r in tail) == old * wrong + new * (len(tail) - wrong)
                    assert rows[-1][2:4] == (3, 1)
                    worst[retry] = max(worst[retry], wrong)
        print(f"| {k} | {2 * k} | {worst[0]} | {worst[1]} |")

    # Short histories, separated errors, reversals, and probes before readiness.
    rng = random.Random(319)
    for n in (0, 1, 2, 3):
        run("2" * n, 8, 1)
    run("1" * 2048 + "2" * 2048, 1, 1)
    run("1" * 64 + "2" * 64, 4294967295, 1)
    for _ in range(24):
        stream = "".join(rng.choice("12") * rng.randrange(1, 14) for _ in range(16))
        for policy in POLICIES.values():
            run(stream, *policy)
    print(f"\nAll {runs} native runs and {ticks} ticks matched the independent checker.")
    print("\n## Retry trace around the switch\n")
    print("| Tick | Band | Dial | Probed | Errors so far | Resets | Evidence size |")
    print("|---:|---:|---:|---:|---:|---:|---:|")
    for t in (64, 65, 71, 72, 73, 74, 75, 76):
        print("| " + " | ".join(map(str, (t, flip[t - 1], *traces["flip", "retry"][t - 1]))) + " |")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "radio"
        subprocess.run([GOODBOY, "release", str(exe), "radio.boy", "bench.boy"],
                       cwd=ROOT, check=True, env=dict(os.environ, TMPDIR=tmp))
        check(exe)
