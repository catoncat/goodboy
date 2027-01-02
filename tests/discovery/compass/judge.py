#!/usr/bin/env python3
"""Usage: python3 judge.py BIN_DIR

Both walks start at (1, 0) and sum fourth powers of distance from the origin.
H chooses zero or half a turn, Q chooses either quarter turn, and S takes
one compass step. Only the southward step changes, from length one to two.

Write q = x*x + y*y. In compass the questions 1, q, q*q suffice. The S
pulls are 4, 4*q + 4, and 4*q*q + 16*q + 4. Both turns double each sum.
H and Q each leave totals (2, 2, 2), yet in longsouth HS gives 90 and QS
gives 114. The old list therefore cannot determine the next readout.

The lookahead method compares each missing question with its one-step pulls.
Pulling through H cancels odd terms, so a simpler question can appear one
step ahead. Keeping the original gaps in the pool guarantees an independent
proposal whenever a gap remains. Neither walk raises polynomial degree.
"""

from collections import Counter
from itertools import product
from pathlib import Path
import re
import subprocess
import sys


def oracle(word, south):
    # For each path isometry g, |g(start)| = |start - inverse(g)(0)|.
    # Trace the origin backwards, keeping multiplicities at coincident sites.
    sites = Counter({(0, 0): 1})
    for token in reversed(word):
        prev = Counter()
        for (x, y), count in sites.items():
            if token == "H":
                points = ((x, y), (-x, -y))
            elif token == "Q":
                points = ((y, -x), (-y, x))
            else:
                points = ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + south))
            for point in points:
                prev[point] += count
        sites = prev
    return sum(n * ((x - 1)**2 + y*y)**2 for (x, y), n in sites.items())


def check(exe, words, south):
    try:
        result = subprocess.run([str(exe), *words], stdout=subprocess.PIPE,
                                check=True, timeout=5)
    except (OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"{exe.name} failed: {str(exc)[:240]}")
    lines = result.stdout.splitlines()
    if len(lines) != len(words):
        raise SystemExit(f"{exe.name}: expected {len(words)} lines, got {len(lines)}")
    for word, line in zip(words, lines):
        expected = oracle(word, south)
        if not re.fullmatch(rb"[+-]?[0-9]+", line) or int(line) != expected:
            raise SystemExit(f"{exe.name} {word!r}: expected {expected}, got {line[:80]!r}")
    print(f"{exe.name}: passed {len(words)} words")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__.splitlines()[0])
    directory = Path(sys.argv[1]).resolve()
    words = ["".join(w) for n in range(8) for w in product("HQS", repeat=n)]
    for stem, south in (("compass", 1), ("longsouth", 2)):
        check(directory / stem, words, south)
