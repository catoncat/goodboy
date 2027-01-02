#!/usr/bin/env python3
"""Run with an absolute goodboy path. --snapshot replaces only main."""
import argparse
from functools import lru_cache
from itertools import combinations, combinations_with_replacement, groupby
from math import comb, prod
import os
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
MASK = 2**32 - 1


def lift(first, last):
    if first <= last:
        return 0
    fixed = 6750000 if last in (0, 1) else 2750000
    return fixed + 1250000 * (first - last)


def lab(left, peak, right):
    control = max(left, right)
    if control < 4 <= peak:
        return 45 * (peak - control) + 80 * (left < right)
    return 0


def review(*posts):
    markets, rails = zip(*(divmod(p, 2) for p in posts))
    home, foreign = markets[:2]
    if home == foreign or markets != (home, foreign, foreign, home):
        return 0
    costs = (6250, 12500, 3750)
    return 27500 + sum(cost for cost, x, y in zip(costs, rails, rails[1:]) if x != y)


CASES = [
    ("dock", 2, 11, lift, 88),
    ("cold", 3, 7, lab, 38),
    ("clearing", 4, 8, review, 20),
]


def histories(edits):
    live = []
    for event in edits:
        if event is None:
            if live:
                live.pop()
        else:
            live.append(event)
        yield tuple(live)


def direct(xs, order, mod, price):
    keys = (x % mod for x in xs)
    return sum(price(*t) for t in combinations(keys, order)) & MASK


def grouped(xs, order, mod, price):
    # Choose positions within consecutive equal runs by binomial multiplicity.
    runs = [(key, len(list(g))) for key, g in groupby(x % mod for x in xs)]
    total = 0
    for selection in combinations_with_replacement(range(len(runs)), order):
        weight = prod(comb(runs[i][1], len(list(g))) for i, g in groupby(selection))
        if weight:
            total += weight * price(*(runs[i][0] for i in selection))
    return total & MASK


def small():
    return [None, None, 1, 4, 5, 0, None, 1, None, None, 6, 2, 0,
            MASK, 0, MASK, MASK, 2**31, 2**31 - 1] + [None] * 15


def mixed(peak):
    rng = Random(97031 + peak)
    edits = []
    while len(edits) < 1200:
        initial = [rng.getrandbits(32) for _ in range(peak)]
        rewind = rng.randint(peak // 4, peak // 2)
        edits += initial + [None] * rewind
        edits += [initial[-1]] * (rewind // 2)
        edits += [rng.getrandbits(32) for _ in range(rewind - rewind // 2)]
        edits += [None] * (peak + 2)
    return edits


def deep(mod):
    base = (MASK // mod - 1) * mod
    edits = [base + key for key in (1, 4, 5, 0, 3) for _ in range(160)]
    return edits + [None] * 337 + [base + 1] * 113 + [None] * 578


PLAIN_MAIN = """fn main() {
    while true {
        let line = read_line();
        if eof() { break; }
        let xs = new u32[u32(parse(line))];
        each i in len(xs) { xs[i] = u32(parse(read_line())); }
        print(show(total(xs)));
    }
}
"""


def run(args, tmp, label, data=b""):
    try:
        result = subprocess.run(args, input=data, capture_output=True, timeout=30,
                                cwd=tmp, env=dict(os.environ, TMPDIR=str(tmp)))
    except subprocess.TimeoutExpired:
        raise SystemExit(f"{label} timed out") from None
    if result.returncode:
        raise SystemExit(f"{label} exited {result.returncode}")
    return result


def check(exe, data, expected, label):
    output = run([exe], exe.parent, label, data).stdout
    if output != expected:
        actual, wanted = output.splitlines(keepends=True), expected.splitlines(keepends=True)
        pos = next((i for i, (a, b) in enumerate(zip(actual, wanted)) if a != b),
                   min(len(actual), len(wanted)))
        raise SystemExit(f"{label} mismatch at output {pos + 1}")


def stream(edits, oracle, args):
    data = "".join("-\n" if x is None else f"{x}\n" for x in edits)
    expected = "".join(f"{oracle(xs, *args)}\n" for xs in histories(edits))
    return data.encode(), expected.encode()


def test(goodboy, tmp, snapshot, case):
    name, order, mod, price, peak = case
    source = ROOT / (name + ".boy")
    args = order, mod, lru_cache(maxsize=4096)(price)
    sample = small()
    for xs in histories(sample + [1] * 4 + [4] * 3 + [5] * 3 + [0] * 4):
        if direct(xs, *args) != grouped(xs, *args):
            raise SystemExit(f"{name} oracle disagreement")
    edits = sample + mixed(peak)
    data, expected = stream(edits, direct, args)
    if snapshot:
        plain = tmp / (name + ".boy")
        plain.write_text(source.read_text().split("fn main()", 1)[0] + PLAIN_MAIN)
        exe = tmp / name
        run([goodboy, "release", exe, plain], tmp, name + " plain build")
        rows = "".join(f"{len(xs)}\n" + "".join(f"{x}\n" for x in xs)
                       for xs in histories(edits))
        check(exe, rows.encode(), expected, name + " plain")
        print(name, "plain OK")
        return

    for mode in ("--explain", "--history=batch"):
        label = f"{name} {mode}"
        exe = tmp / (name + ("-watch" if mode == "--explain" else "-batch"))
        result = run([goodboy, "release", exe, mode, source], tmp, label + " build")
        check(exe, data, expected, label)
        if mode == "--explain":
            if not result.stderr.strip():
                raise SystemExit(label + " produced no diagnostics")
            check(exe, *stream(deep(mod), grouped, args), label + " deep")
        print(label, "OK", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("goodboy", type=Path)
    parser.add_argument("--snapshot", action="store_true")
    opts = parser.parse_args()
    if not (opts.goodboy.is_absolute() and opts.goodboy.is_file() and
            os.access(opts.goodboy, os.X_OK)):
        parser.error("expected an absolute executable goodboy path")
    with TemporaryDirectory(dir=Path.cwd()) as folder:
        for case in CASES:
            test(opts.goodboy, Path(folder), opts.snapshot, case)
