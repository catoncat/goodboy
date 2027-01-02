"""Check two versions of a positioning jig. Run with python3 judge.py BIN_DIR.

A strip starts centered at mark 0. A advances it one mark. U is a pulse
whose direction was lost, so either a forward or a backward step fits the
log. T turns the strip end for end about 0. H homes it to 0. The desired
mark is +1. Sum the squared final error over all possible log histories,
including histories that finish at the same mark.

In the retrofit the home switch can fail silently. Each H either homes
or leaves the strip alone, even when it is already centered. To give large
misses more weight, the new inspection score sums fourth powers of errors.
"""

from itertools import product
from math import comb
from pathlib import Path
from random import Random
import re
import subprocess
import sys


def tail_score(tail, power):
    """All home attempts in this suffix failed. Work backward from the target."""
    sign = 1
    offset = -1
    for token in reversed(tail):
        if token == "T":
            sign = -sign
        elif token == "A":
            offset += sign

    # A later turn can swap the two directions of an unknown pulse.
    # Exactly k positive contributions still occur in C(n, k) histories.
    n = tail.count("U")
    return sum(comb(n, k) * (offset + 2 * k - n) ** power for k in range(n + 1))


def oracle(word, retrofit):
    if not retrofit:
        cut = word.rfind("H") + 1
        return (1 << word[:cut].count("U")) * tail_score(word[cut:], 2)

    # Partition by the last successful home, including no success at all.
    # Before that home every U and H doubles the number of erased histories.
    total = tail_score(word, 4)
    choices = 0
    for i, token in enumerate(word):
        if token == "H":
            total += (1 << choices) * tail_score(word[i + 1:], 4)
        if token in "UH":
            choices += 1
    return total


def words():
    for length in range(7):
        for letters in product("AUTH", repeat=length):
            yield "".join(letters)
    yield from (
        "A" * 73,
        "A" * 32 + "T" + "A" * 33,
        "U" * 15,
        "H" * 18,
        "UH" * 8,
        "HU" * 8,
        "ATUATH" * 7,
        "U" * 9 + "H" + "TAA" * 11 + "U" * 4,
        "AT" * 512 + "UTA",
    )
    rng = Random(317)
    for length in range(7, 49):
        for _ in range(2):
            letters = [rng.choice("UH" if i % 4 == 0 else "AT") for i in range(length)]
            rng.shuffle(letters)
            yield "".join(letters)


def check(exe, cases, retrofit):
    for start in range(0, len(cases), 256):
        batch = cases[start:start + 256]
        try:
            result = subprocess.run([str(exe), *batch], stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, timeout=5)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise SystemExit(f"{exe.name} failed at case {start} ({str(error)[:200]})")
        if result.returncode:
            raise SystemExit(f"{exe.name} exited {result.returncode} at case {start} "
                             f"with stderr {result.stderr[:200]!r}")
        lines = result.stdout.splitlines()
        if len(lines) != len(batch):
            raise SystemExit(f"{exe.name} returned {len(lines)} lines for "
                             f"{len(batch)} words at case {start}")
        for word, line in zip(batch, lines):
            expected = oracle(word, retrofit)
            if not re.fullmatch(rb"[+-]?[0-9]+", line) or int(line) != expected:
                raise SystemExit(f"{exe.name} on {word!r} expected {expected}, "
                                 f"got {line[:100]!r}")
    print(f"{exe.name} passed {len(cases)} words")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 judge.py BIN_DIR")
    directory = Path(sys.argv[1]).resolve()
    cases = list(words())
    check(directory / "jig", cases, False)
    check(directory / "retrofit", cases, True)


if __name__ == "__main__":
    main()
