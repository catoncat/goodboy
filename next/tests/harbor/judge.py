"""Run the harbor festival suite with python3 judge.py DIR."""

import re
import subprocess
import sys
from functools import lru_cache
from itertools import combinations, product
from pathlib import Path


def meals(separate):
    rows = {}
    for order in product(range(6), repeat=2):
        for extra in product(range(3), repeat=2):
            loads = [x + y for x, y in zip(order, extra)]
            if not separate:
                loads = [sum(loads)]
            count = sum(len(range(0, n, 3)) for n in loads)
            rows[order, extra] = {count}
    return rows


def suite():
    yield "LanternFerry", {
        ((pier,), ((pier + hops) % 7,)): {hops}
        for pier in range(7) for hops in (1, 2)
    }
    yield "BlackoutBooth", {
        (busy, (dead,)): set(range(5)).difference(busy, [dead])
        for busy in combinations(range(5), 2) for dead in range(5)
    }
    yield "PicnicPool", meals(False)
    yield "SesameSplit", meals(True)
    duels = {}
    for scores in product(range(4), repeat=3):
        for absent in range(3):
            playing = set(range(3)) - {absent}
            best = max(scores[i] for i in playing)
            duels[scores, (absent,)] = {i for i in playing if scores[i] == best}
    yield "BuskerDuel", duels
    yield "TideWindow", {
        ((moor, sail), ()): {t for t in range(moor, sail - 1) if 6 not in (t, t + 1)}
        for moor in range(9) for sail in range(moor + 4, 13)
    }


def minimum(rows):
    # One bit per early tuple. For each late input a shared symbol must
    # permit one common answer. Illegal tuples impose no restriction.
    early = sorted({e for e, _ in rows})
    full = (1 << len(early)) - 1
    groups = {full}
    for late in sorted({l for _, l in rows}):
        column = [rows.get((e, late)) for e in early]
        answers = set().union(*(s for s in column if s))
        masks = {sum(1 << i for i, s in enumerate(column) if s is None or a in s)
                 for a in answers}
        possible = {g & m for g in groups for m in masks} - {0}
        groups = {g for g in possible if not any(g != h and g & h == g for h in possible)}

    # A cover suffices since overlaps can be assigned to either symbol.
    @lru_cache(None)
    def cover(left):
        if not left:
            return 0
        first = left & -left
        return 1 + min(cover(left & ~g) for g in groups if g & first)

    return cover(full)


def run(binary, batch):
    data = "".join(" ".join(map(str, e + l)) + "\n" for e, l in batch)
    proc = subprocess.run([str(binary)], input=data.encode("ascii"), timeout=2,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True)
    lines = proc.stdout.splitlines()
    if len(lines) != len(batch):
        raise ValueError(f"expected {len(batch)} output lines, got {len(lines)}")
    for key, line in zip(batch, lines):
        fields = line.split()
        if len(fields) != 2 or not all(re.fullmatch(rb"[+-]?[0-9]+", f) for f in fields):
            raise ValueError(f"{key}: malformed output {line[:80]!r}")
        yield key, tuple(map(int, fields))


def check(binary, rows, optimum):
    seen, encoder, decoder = {}, {}, {}
    keys = list(rows)
    for batch in (keys + keys[::-1], keys[::-1]):
        for key, result in run(binary, batch):
            early, late = key
            message, answer = result
            if message < 0:
                raise ValueError(f"{key}: negative symbol")
            if seen.setdefault(key, result) != result:
                raise ValueError(f"{key}: inconsistent repeat")
            if encoder.setdefault(early, message) != message:
                raise ValueError(f"{key}: symbol depends on late input")
            if decoder.setdefault((message, late), answer) != answer:
                raise ValueError(f"{key}: answer varies for the same symbol and late input")
            if answer not in rows[key]:
                raise ValueError(f"{key}: rejected answer {answer}")
    used = len(set(encoder.values()))
    if used != optimum:
        raise ValueError(f"used {used} symbols")


def main(directory):
    failed = 0
    for name, rows in suite():
        optimum = minimum(rows)
        label = f"{name} ({len(rows)} legal cases, minimum {optimum} symbols)"
        try:
            check(directory / name, rows, optimum)
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            print(f"FAIL {label}: {error}")
            failed += 1
        else:
            print(f"PASS {label}")
    return int(bool(failed))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 judge.py DIR")
    sys.exit(main(Path(sys.argv[1]).absolute()))
