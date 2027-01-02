"""Exact independent oracle for the finite button worlds in INTERFACE.md.

Run python3 -B tests/experience43/judge.py [worlds.txt] to print one answer
per input line. No training data or compiled solver is consulted.
"""
import argparse
import sys

MAX_DEPTH = 16
MAX_STATES = 60_000


def _world(line):
    n, m, *cells = map(int, line.split())
    if not (2 <= n <= 64 and 2 <= m <= 12 and len(cells) == (m + 1) * n):
        raise ValueError("invalid world dimensions")
    transitions, goal = cells[:-n], cells[-n:]
    if any(not 0 <= v < n for v in transitions) or any(not 0 <= v <= n for v in goal):
        raise ValueError("symbol outside world")
    rows = [transitions[i:i + n] for i in range(0, m * n, n)]
    return n, rows, goal


def replay(line: str, word: str) -> bool:
    """Verify a proposed positive answer directly, without checking minimality."""
    n, rows, goal = _world(line)
    if not word or len(word) > MAX_DEPTH:
        return False
    actions = [] if word == "_" else [ord(c) - ord("a") for c in word]
    if any(not 0 <= a < len(rows) for a in actions):
        return False
    for start, want in enumerate(goal):
        if want == n:
            continue
        actual = start
        for button in actions:
            actual = rows[button][actual]
        if actual != want:
            return False
    return True


def reference(line: str) -> str:
    """Return the shortlex optimum, '-' for exhausted closure, '?' for a limit."""
    n, rows, goal = _world(line)
    # Each byte is the image of one starting symbol. Keep every column for
    # state counting, including those the target leaves unconstrained.
    identity = bytes(range(n))
    required = [(i, want) for i, want in enumerate(goal) if want != n]
    if all(i == want for i, want in required):
        return "_"
    # Translate the whole word image in one operation. Only bytes 0..n-1
    # can occur. The padding is required by Python's translation table API.
    moves = [(chr(ord("a") + j), bytes(row).ljust(256, b"\0"))
             for j, row in enumerate(rows)]
    seen = {identity}
    layer = [(identity, "")]
    first, value = required[0]
    for _ in range(MAX_DEPTH):
        following = []
        for vector, prefix in layer:
            for letter, table in moves:
                result = vector.translate(table)
                if result in seen:
                    continue
                seen.add(result)
                word = prefix + letter
                if result[first] == value and all(result[i] == want for i, want in required):
                    return word
                if len(seen) == MAX_STATES:
                    return "?"
                following.append((result, word))
        if not following:
            return "-"
        layer = following
    return "?"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("worlds", nargs="?", type=argparse.FileType("r"), default=sys.stdin)
    source = parser.parse_args().worlds
    for number, line in enumerate(source, 1):
        try:
            print(reference(line))
        except ValueError as error:
            parser.error(f"line {number} has invalid input ({error})")
