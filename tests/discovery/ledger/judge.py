"""Run with python3 judge.py DIRECTORY containing executables before and after.

A processor audits incomplete journals for merchants A and B. Posted balances
(a, b) start at (2, -1), with pending net entries (p, q) of (1, 0).
P has four possible payment channels. Two distinct channels credit A one
unit each, the others credit B one or two. R is a one-unit refund from A
or a two-unit refund from B. Both kinds of entry wait for settlement.
S either posts both batches and clears them, or is a failed attempt.
X corrects reversed ownership of the posted accounts only.

The old stress score takes the fourth power of pooled posted cash. New
segregation rules require the sum of the merchants' individual fourth powers.
In particular X can now matter before a settlement, even though the final
score is still symmetric. Every possible journal counts, including ties.
"""

from collections import Counter
from itertools import product
from pathlib import Path
import re
import subprocess
import sys


def cases():
    for size in range(6):
        for letters in product("PRSX", repeat=size):
            yield "".join(letters)
    yield from (
        "PPPPPPPPPS", "R" * 17 + "S", "S" * 18, "PR" * 6,
        "PSXR" * 4, "XRSP" * 4, "PRXS" * 4, "RXPS" * 4,
        "SSXSSXSSXSS", "X" * 256 + "S", "X" * 257 + "S",
        "RSP" + "X" * 129 + "SRXS", "PSRX" + "XXS" * 9 + "PRXS",
        "PPRXSRXSPRSX", "RPPXSXRSPSRX", "RPRPSXSXSXSR",
    )


# Each channel gives (merchant, signed amount, number of journal readings).
A, B = 1, 2
CHANNELS = {"P": ((A, 1, 2), (B, 1, 1), (B, 2, 1)),
            "R": ((A, -1, 1), (B, -2, 1))}


def fourth_moment(word, target):
    # Trace one final quantity backwards. Two bit masks say which posted
    # accounts and which pending entries contribute to it at this point.
    # The offset is the contribution already traced through the suffix.
    paths = Counter({(target, 0, 0): 1})
    for letter in reversed(word):
        prev = Counter()
        for (posted, pending, offset), count in paths.items():
            if letter == "X":
                prev[(3 - posted if posted != 3 else 3, pending, offset)] += count
            elif letter == "S":
                # Success replaces any dependence on later pending entries.
                prev[posted, posted, offset] += count
                prev[posted, pending, offset] += count
            else:
                for merchant, amount, ways in CHANNELS[letter]:
                    delta = amount if pending & merchant else 0
                    prev[posted, pending, offset + delta] += count * ways
        paths = prev

    score = 0
    for (posted, pending, offset), count in paths.items():
        opening = (2 if posted & A else 0) - (1 if posted & B else 0)
        opening += 1 if pending & A else 0
        score += count * (opening + offset) ** 4
    return score


def check(directory, name, words, expected):
    try:
        run = subprocess.run([str(directory / name), *words], stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, timeout=6)
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"{name} failed with {type(error).__name__}", file=sys.stderr)
        return False
    if run.returncode:
        print(f"{name} exited with {run.returncode}", file=sys.stderr)
        return False
    lines = run.stdout.splitlines()
    if len(lines) != len(words):
        print(f"{name} returned {len(lines)} lines for {len(words)} words", file=sys.stderr)
        return False
    for word, line, want in zip(words, lines, expected):
        raw = line.strip()
        if len(raw) > 64 or not re.fullmatch(rb"[+-]?[0-9]+", raw) or int(raw) != want:
            print(f"{name} word {word!r} expected {want}, got {line[:80]!r}", file=sys.stderr)
            return False
    print(f"{name} passed all {len(words)} words")
    return True


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 judge.py DIRECTORY")
    directory = Path(sys.argv[1]).resolve()
    words = list(cases())
    pooled = [fourth_moment(w, A | B) for w in words]
    separate = [fourth_moment(w, A) + fourth_moment(w, B) for w in words]
    old_ok = check(directory, "before", words, pooled)
    new_ok = check(directory, "after", words, separate)
    return 0 if old_ok and new_ok else 1


if __name__ == "__main__":
    sys.exit(main())
