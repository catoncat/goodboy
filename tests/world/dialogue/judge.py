"""Score a two-bit meeting protocol on every pair of busy slots."""

import argparse
import sys
from itertools import product


def optimum(n):
    """Enumerate B's behavior for one first bit, then pair two score vectors."""
    slots = range(n)
    options = [[(r, s) for r in (0, 1) for s in slots if s != b] for b in slots]
    profiles = set()
    for replies in product(*options):
        # For each A type and reply, match the most frequent legal slot.
        profiles.add(tuple(
            sum(max(replies.count((r, s)) for s in slots if s != a) for r in (0, 1))
            for a in slots
        ))
    # Each A type can independently send whichever first bit scores higher.
    return max(sum(max(x, y) for x, y in zip(left, right))
               for left, right in product(profiles, repeat=2))


def read_tables(n, lines):
    tables = {"A": {}, "B": {}}
    for number, line in enumerate(lines, 1):
        if line.startswith("#"):
            continue
        fields = line.split()
        if not fields or fields[0] not in tables:
            raise ValueError(f"line {number}: expected an A or B row")
        side, *values = fields
        width = 4 if side == "A" else 5
        if len(values) != width or not all(v.isascii() and v.isdecimal() for v in values):
            raise ValueError(f"line {number}: expected {side} and {width} unsigned integers")
        busy, *row = map(int, values)
        if busy >= n or busy in tables[side]:
            raise ValueError(f"line {number}: unknown or duplicate {side} type {busy}")
        if side == "A":
            bits, actions = row[:1], row[1:]
            entry = bits[0], actions
        else:
            bits, actions = row[::2], row[1::2]
            entry = tuple(zip(bits, actions))
        if any(bit not in (0, 1) for bit in bits):
            raise ValueError(f"line {number}: expected a bit")
        if any(slot >= n or slot == busy for slot in actions):
            raise ValueError(f"line {number}: illegal action for {side} type {busy}")
        tables[side][busy] = entry
    for side, rows in tables.items():
        if len(rows) != n:
            raise ValueError(f"expected one {side} row per type")
    return tables["A"], tables["B"]


def score(a, b):
    wins = 0
    for first, actions in a.values():
        for responses in b.values():
            reply, slot = responses[first]
            wins += actions[reply] == slot
    return wins


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("n", type=int, choices=(3, 4))
    n = parser.parse_args().n
    try:
        wins = score(*read_tables(n, sys.stdin))
    except ValueError as error:
        print(f"invalid: {error}", file=sys.stderr)
        return 2
    best = optimum(n)
    print(f"successes={wins}/{n*n} optimum={best}/{n*n}")
    return 0 if wins == best else 1


if __name__ == "__main__":
    sys.exit(main())
