"""Exhaustive checker. Each relation maps (early tuple, late tuple) to a set."""

import re
import subprocess
import sys
from itertools import product
from pathlib import Path


def gallery():
    ring = list(range(1, 8))
    targets = (ring, ring[1:] + ring[:1], ring[-1:] + ring[:-1])
    return {((guide,), (visitor,)): {move}
            for move, row in enumerate(targets)
            for visitor, guide in zip(ring, row)}


def charging():
    east = {1: 1, 2: 2, 3: 3}
    west = {1: 4, 2: 5, 3: 6}
    site = set(east.values()) | set(west.values())
    return {((e, w), (job,)): site - {east[e], west[w], job}
            for e, w, job in product(east, west, sorted(site))}


def rehearsal(smallest):
    # Add one occupied room at a time and enumerate attainable headcounts.
    totals = {0}
    possible = {}
    for rooms in range(1, 7):
        totals = {n + size for n in totals for size in range(smallest, 5)}
        if rooms >= 2:
            for n in totals:
                possible.setdefault(n, set()).add(rooms)
    return {((b,), (w,)): possible[b + w]
            for b, w in product(range(6, 16), range(4))}


def minimum(relation):
    """Enumerate the early inputs served by every possible single-symbol decoder."""
    early = sorted({e for e, _ in relation})
    late = sorted({l for _, l in relation})
    full = (1 << len(early)) - 1
    masks = {full}
    for l in late:
        # Ignore inputs illegal at l. A reply unused by any legal row can
        # always be replaced with a used reply without losing coverage.
        replies = set().union(*(a for (e, t), a in relation.items() if t == l))
        columns = {sum(1 << i for i, e in enumerate(early)
                       if (e, l) not in relation or a in relation[e, l])
                   for a in replies}
        masks = {m & c for m in masks for c in columns} - {0}

    # Each symbol fixes one decoder table. Conversely, for any cover, each
    # early tuple can send the index of any covering table. Breadth-first
    # search over unions therefore proves the minimum at the first full cover.
    frontier = seen = {0}
    for count in range(1, len(early) + 1):
        frontier = {a | b for a in frontier for b in masks} - seen
        if full in frontier:
            return count
        seen = seen | frontier
    raise ValueError("oracle has no cover")


def check(path, relation, optimum):
    rows = sorted(relation)
    batch = ''.join(' '.join(map(str, e + l)) + '\n' for e, l in rows)
    run = subprocess.run([str(path)], input=batch.encode('ascii'),
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                         timeout=15, check=True)
    lines = run.stdout.split(b'\n')
    if lines[-1] == b'':
        lines.pop()
    if len(lines) != len(rows):
        raise ValueError(f"expected {len(rows)} lines, got {len(lines)}")

    encoder, decoder = {}, {}
    for i, ((e, l), line) in enumerate(zip(rows, lines), 1):
        if not re.fullmatch(rb'[ \t]*[+-]?[0-9]+[ \t]+[+-]?[0-9]+[ \t]*\r?', line):
            raise ValueError(f"line {i} expected two decimal integers")
        raw, reply = line.split()
        # Normalize arbitrarily numbered symbols without assuming a bit width.
        symbol = raw.lstrip(b'+-').lstrip(b'0') or b'0'
        if raw.startswith(b'-') and symbol != b'0':
            raise ValueError(f"line {i} negative symbol")
        answer = int(reply)
        if encoder.setdefault(e, symbol) != symbol:
            raise ValueError(f"line {i} symbol varies with late input for {e}")
        if decoder.setdefault((symbol, l), answer) != answer:
            raise ValueError(f"line {i} answer varies for the same symbol and late input {l}")
        if answer not in relation[e, l]:
            raise ValueError(f"line {i} illegal answer for {e + l}")
    used = len(set(encoder.values()))
    if used != optimum:
        raise ValueError(f"used {used} symbols, minimum is {optimum}")
    return used


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python3 judge.py EXECUTABLE_DIRECTORY")
    root = Path(sys.argv[1]).absolute()
    failed = False
    for stem, relation in [('gallery', gallery()), ('charging', charging()),
                           ('rehearsal', rehearsal(3)), ('rehearsal_duets', rehearsal(2))]:
        optimum = minimum(relation)
        try:
            used = check(root / stem, relation, optimum)
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            failed = True
            print(f"{stem} FAIL {error}")
        else:
            print(f"{stem} PASS {len(relation)} legal tuples, {used} symbols, minimum {optimum}")
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
