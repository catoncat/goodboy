"""Deterministic finite worlds. Call world(i) for i in range(3)."""

from itertools import permutations, product


def _table(states, buttons, step):
    ids = {s: i for i, s in enumerate(states)}
    return [[ids[step(s, b)] for s in states] for b in buttons]


def _first():
    w, h = 5, 7
    states = list(product(range(w), range(h)))
    buttons = [(k, 0) for k in (1, -1, 2, -2)]
    buttons += [(0, k) for k in (1, -1, 2, -2)]

    def step(s, b):
        x, y = s
        dx, dy = b
        turns, x = divmod(x + dx, w)
        if turns % 2:
            y = -y
        return x, (y + dy) % h

    return _table(states, buttons, step)


def _second():
    alphabet = range(4)
    states = [(a, b, c) for a, b, c in product(alphabet, repeat=3)
              if a != b and b != c]
    buttons = list(product((False, True), alphabet))

    def step(s, button):
        right, k = button
        a, b, _ = s[::-1] if right else s
        t = (k if k != a else b, a, b)
        return t[::-1] if right else t

    return _table(states, buttons, step)


def _third():
    states = list(permutations(range(4)))
    buttons = [p for p in states if p != states[0]
               and all(p[p[j]] == j for j in range(4))]

    def step(s, p):
        if any(i == j for i, j in enumerate(p)):
            return tuple(s[j] for j in p)
        return tuple(p[j] for j in s)

    return _table(states, buttons, step)


def world(i: int) -> list[list[int]]:
    """Return a fresh button-by-reading table for world 0, 1 or 2."""
    if type(i) is not int or i not in (0, 1, 2):
        raise ValueError("world index must be 0, 1 or 2")
    return (_first, _second, _third)[i]()
