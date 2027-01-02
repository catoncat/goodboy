"""Build the two examples and the native control, then check by enumeration."""
from itertools import combinations, product
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
GOODBOY = Path(os.environ.get("GOODBOY", "build/goodboy")).resolve()


def run(program, *args, error=None):
    p = subprocess.run([work / program, *map(str, args)], cwd=work, text=True,
                       capture_output=True, timeout=15)
    if error:
        assert (p.returncode, p.stdout, p.stderr.strip()) == (2, "", "goodboy: " + error), p
    else:
        assert p.returncode == 0, p.stderr
    return p.stdout.splitlines()


def check(line, n, rows, prices):
    first, live, cost, chosen, kept = map(int, line.split())
    blocked = [{c for c in range(n) if r & (1 << c)} for r in rows]

    def survivors(ids):
        return set(range(n)).difference(*(blocked[i] for i in ids))

    def total(ids):
        return sum(prices[i] for i in ids)

    target = survivors(range(len(rows)))
    assert first == min(target, default=n) and live == sum(1 << c for c in target)
    # Positive prices let us ignore empty exclusions, even in the 32-row test.
    useful = [i for i, r in enumerate(rows) if r]
    best = min(total(s) for k in range(len(useful) + 1)
               for s in combinations(useful, k) if survivors(s) == target)
    assert cost == best, (rows, prices, cost, best)

    def witness_price(mask):
        assert 0 <= mask < 1 << len(rows)
        ids = {i for i in range(len(rows)) if mask & (1 << i)}
        assert survivors(ids) == target
        assert all(survivors(ids - {i}) != target for i in ids)
        return total(ids)

    assert witness_price(chosen) == cost
    return first, live, cost, chosen, witness_price(kept)


def compare(n, rows, prices):
    line, = run("control", n, len(rows), *rows, *prices)
    return check(line, n, rows, prices)


def example(app, args, predictions, seen, prices, label=None):
    report, masks = run(app, *args, *prices)
    rows = [sum(1 << c for c, p in enumerate(predictions) if p[i] != v)
            for i, v in enumerate(seen)]
    assert masks == "exclusions" + "".join(f" {r}" for r in rows)
    n = len(predictions)
    first, live, cost, chosen, native = compare(n, rows, prices)
    assert report == f"first {first} survivors {live} cost {cost} records {chosen}"
    if label:
        controls = [native]
        pairs = list(zip(rows, prices))
        for order in (pairs[::-1], sorted(pairs, key=lambda pair: -pair[1])):
            result = compare(n, *zip(*order))
            assert result[:3] == (first, live, cost)
            controls.append(result[-1])
        print(f"{label:16} {cost:5} {controls[0]:7} {controls[1]:8} {controls[2]:10}")
        assert controls == {"town": [12, 1, 1], "till at 50": [12, 50, 50],
                            "register": [6, 8, 2]}[label]
    return first, live, cost, chosen


def town():
    # Day-0 fees are 5, 3 and 4. Only the first can exceed available cash.
    predictions = []
    for c in range(8):
        fees = [v if c & (1 << i) else 0 for i, v in enumerate((5, 3, 4))]
        batches, till = divmod(30 + sum(min(f, 4) for f in fees), 11)
        predictions.append([2 * batches, till, int(fees[0] == 5), *fees])
    prices = [1, 1, 2, 4, 4, 4]
    for c, seen in enumerate(predictions):
        assert example("receipts", seen, predictions, seen, prices)[1] == 1 << c
    seen = [6, 5, 1, 5, 0, 4]
    assert example("receipts", seen, predictions, seen, prices, "town") == (5, 32, 1, 2)
    dear = [1, 50, 2, 4, 4, 4]
    assert example("receipts", seen, predictions, seen, dear, "till at 50") == (5, 32, 10, 52)
    mixed = [6, 5, 0, 5, 0, 4]
    assert example("receipts", mixed, predictions, mixed, prices) == (8, 0, 3, 6)
    return seen + prices


def circuit():
    # Independent delay formula. A clamp reaches stage j after j-pos ticks.
    def trace(s, fault):
        pos, value = divmod(fault - 1, 2)

        def stage(t, j):
            if fault and j >= pos and t >= j - pos:
                return value
            return int(s[t-j]) if t >= j else 0

        return [sum(stage(t, j) for j in range(3)) % 2 for t in range(len(s))]

    stream = "10110010"
    prices = [2, 1, 6, 2, 5, 1, 3, 2]
    for length in range(1, len(stream) + 1):
        s = stream[:length]
        pred = [trace(s, c) for c in range(7)]
        for c, seen in enumerate(pred):
            parity = "".join(map(str, seen))
            label = "register" if c == 5 and s == stream else None
            result = example("circuit", [s, parity], pred, seen, prices[:length], label)
            if c == 5 and length == 1:
                assert result[1] == 45
            if label:
                assert parity == "11101011" and result == (5, 32, 2, 34)
    return [stream, "11101011", *prices]


def panels():
    lines = iter(run("control"))
    count = cheaper = 0
    for n in range(4):
        for m in range(5):
            for code, cols in enumerate(product(range(1 << n), repeat=m)):
                prices = [1 + (3*i + code) % 5 for i in range(m)]
                _, _, cost, _, native = check(next(lines), n, cols[::-1], prices)
                count += 1
                cheaper += cost < native
    assert next(lines, None) is None and (count, cheaper) == (5058, 1554)
    print(f"{count} panels checked, {cheaper} strictly cheaper than deletion")
    assert compare(4, [7, 3, 5, 6], [6, 5, 4, 3]) == (3, 8, 6, 1, 7)
    boundary = compare(12, [2047] + [0]*30 + [2048], [2**32 - 1]*32)
    assert boundary == (12, 0, 8589934590, 2**31 + 1, 8589934590)
    for args in [(13, 0), (1, 33, *([1]*66)), (1, 1, 1)]:
        run("control", *args, error="panel too large or missing prices")
    for pair in [(1, 0), (2, 1)]:
        run("control", 1, 1, *pair, error="invalid row or price")


def verify():
    for app in ("control", "receipts", "circuit"):
        run(GOODBOY, "build", work / app, HERE / (app + ".boy"))
    print("case             exact  source  reverse  expensive first")
    town_args = town()
    circuit_args = circuit()
    for price in (-1, 2**32):
        run("circuit", "1", "1", price, error="expected an unsigned 32-bit value")
    panels()
    # Remove only trial in a temporary copy. Each state guard must now fire.
    panel = (HERE / "panel.boy").read_text()
    assert panel.count("trial predict") == 1
    (work / "panel.boy").write_text(panel.replace("trial predict", "predict"))
    shutil.copy(HERE / "cover.boy", work)
    for app, args, error in [("receipts", town_args, "settlement leaked"),
                             ("circuit", circuit_args, "register leaked")]:
        source = shutil.copy(HERE / (app + ".boy"), work)
        run(GOODBOY, "build", work / "bare", source)
        run("bare", *args, error=error)
    print("Boundaries and both trial removal checks passed")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions to run this check")
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        os.environ["TMPDIR"] = directory
        verify()
