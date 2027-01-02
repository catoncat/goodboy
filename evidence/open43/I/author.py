"""Frozen four-symbol instruments. Python 3.11+, no files or global RNG state."""
from random import Random

_WIDTHS = (3, 4, 4, 5, 5, 5, 5, 6, 6, 6, 6, 6,
           6, 7, 7, 7, 7, 7, 7, 8, 8, 8, 8, 8)


class _Draw:
    # Only use Random.random(), whose seeded sequence is stable across versions.
    def __init__(self, seed):
        self.u = Random(seed).random

    def pick(self, seq):
        return seq[int(len(seq) * self.u())]

    def perm(self, n):
        a = list(range(n))
        for i in range(n - 1, 0, -1):
            j = int((i + 1) * self.u())
            a[i], a[j] = a[j], a[i]
        return a


def _bands(d, scores):
    """Place three thresholds only between occupied energy levels."""
    hist = {}
    for s in scores:
        hist[s] = hist.get(s, 0) + 1
    levels = sorted(hist)
    if len(levels) < 4:
        return []
    prefix = [0]
    for s in levels:
        prefix.append(prefix[-1] + hist[s])
    cuts = []
    for i, center in enumerate((23, 49, 76)):
        target = (center + d.pick((-8, -4, 0, 4, 8))) * len(scores)
        lo = cuts[-1] + 1 if cuts else 1
        hi = len(levels) - (3 - i)
        cuts.append(min(range(lo, hi + 1), key=lambda k: abs(100 * prefix[k] - target)))
    label = {s: sum(j >= c for c in cuts) for j, s in enumerate(levels)}
    return [label[s] for s in scores]


def _weir(d, n, mode, rows):
    # Loads pass through two banks with different coupling laws.
    w = [d.pick((1, 2, 2, 3, 4, 5)) for _ in range(n)]
    k = d.pick(range(max(1, n // 2 - 1), n // 2 + 2))
    cap = max(1, sum(w[:k]) * d.pick((2, 3, 4)) // 5)
    scores = []
    for b in rows:
        left = sum(w[j] * b[j] for j in range(k))
        right = sum(w[j] * b[j] for j in range(k, n))
        if mode == 0:
            s = left + right
        elif mode == 1:
            s = min(left, cap) + right
        elif mode == 2:
            s = 2 * max(left, right) + min(left, right)
        elif mode == 3:
            s = left + right + min(left, right) * 2
        elif mode == 4:
            s = left + right + (2 * right if left >= cap else 0)
        else:
            s = abs(2 * left - right) + min(left, right)
        scores.append(s)
    return _bands(d, scores)


def _spindle(d, n, mode, rows):
    # The active switches compose operations on a four-position spindle.
    ops = []
    for i in range(n):
        q = d.pick((1, 2, 3))
        if mode == 0:
            p = [x ^ q for x in range(4)]
        elif mode == 1:
            p = [(x + q) % 4 for x in range(4)]
        elif mode == 2:
            sign = -1 if i % 3 == 1 else 1
            if i == 0:  # The first turn must fail to commute with the next reflection.
                q = d.pick((1, 3))
            elif i == 1:
                q = 2  # Two fixed points make the reflection context-dependent.
            p = [(sign * x + q) % 4 for x in range(4)]
        elif mode == 3:
            p = d.perm(4)
            if i % 2 == 0:
                a, b = p[:2]
                p = list(range(4))
                p[a], p[b] = b, a
        elif mode == 4:
            step = d.pick((-2, -1, 1, 2))
            p = [max(0, min(3, x + step)) for x in range(4)]
        else:
            p = d.perm(4)
            if i % 3 == 2:
                p[0] = p[q]
        ops.append(p)
    result = []
    for b in rows:
        x = 0
        for active, op in zip(b, ops):
            if active:
                x = op[x]
        result.append(x)
    return result


def _inlay(d, n, mode, rows):
    # A nominal two-switch reading is overprinted in conditional regions.
    rest = list(range(2, n))
    if mode == 0:
        sizes = [len(rest)]
    elif mode == 1:
        sizes = [1, len(rest) - 1]
    elif mode == 2:
        sizes = [len(rest) // 2, (len(rest) + 1) // 2]
    elif mode == 3:
        sizes = [2] * (len(rest) // 2) + [1] * (len(rest) % 2)
    elif mode == 4:
        sizes = [len(rest) - 1, 1]
    else:
        sizes = [1] * len(rest)
    rules = []
    for j, size in enumerate(sizes):
        indices, rest = rest[:size], rest[size:]
        if mode == 4 and j:
            indices += [2, 3]
        if mode == 5:
            indices += [2 + (j + 1) % (n - 2)]
        a, b, c, e = d.perm(4)
        change = list(range(4))
        if mode == 0:
            change[a], change[b], change[c] = b, c, a
        elif mode in (1, 5):
            change[a] = b
        elif mode == 2:
            change = [x ^ (j + 1) for x in range(4)]
        elif mode == 3:
            change[a], change[b] = b, a
        else:
            change = [b, c, e, a] if not j else [a] * 4
        rules.append((indices, change))
    result = []
    for bits in rows:
        x = 2 * bits[0] + bits[1]
        for indices, change in rules:
            if all(bits[i] for i in indices):
                x = change[x]
        result.append(x)
    return result


def _crease(d, n, mode, rows):
    # A signed bond costs energy if its endpoints violate its preferred parity.
    # Vertex n is a fixed clamp. A free sheet admits simultaneous inversion.
    if mode in (0, 3):
        edges = [(i - 1, i) for i in range(1, n)]
    elif mode in (1, 4):
        edges = [(d.pick(range(i)), i) for i in range(1, n)]
    else:
        edges = [(i, (i + 1) % n) for i in range(n)]
    if mode >= 3:
        edges.append((d.pick(range(n)), n))
    if mode in (2, 4, 5):
        extra = [(i, j) for i in range(n) for j in range(i + 1, n)
                 if (i, j) not in edges and (j, i) not in edges]
        for _ in range(min(len(extra), 1 + (mode == 5) * (n // 2))):
            edge = d.pick(extra)
            edges.append(edge)
            extra.remove(edge)
    bonds = [(i, j, d.pick((0, 1)), d.pick((1, 1, 2, 3, 4))) for i, j in edges]
    scores = []
    for row in rows:
        b = row + (0,)
        scores.append(sum(w * (b[i] ^ b[j] ^ flip) for i, j, flip, w in bonds))
    return _bands(d, scores)


_FAMILIES = (('weir', _weir), ('spindle', _spindle),
             ('inlay', _inlay), ('crease', _crease))


def _make(family, index):
    n = _WIDTHS[index]
    mode = (index + (0, 3, 0, 3)[family]) % 6
    rows = [tuple((x >> j) & 1 for j in range(n)) for x in range(1 << n)]
    for attempt in range(512):
        d = _Draw(0x7C84B100000 + (family << 24) + (index << 12) + attempt)
        t = _FAMILIES[family][1](d, n, mode, rows)
        if not t or min(t.count(c) for c in range(4)) * 32 < len(t):
            continue
        if any(all(t[x] == t[x ^ (1 << j)] for x in range(len(t))) for j in range(n)):
            continue
        pins = d.perm(8)[:n]
        mask = d.pick(range(1 << n))
        colors = d.perm(4)
        return bytes(colors[t[mask ^ sum(((x >> pin) & 1) << j
                                         for j, pin in enumerate(pins))]] for x in range(256))
    raise RuntimeError((family, index))


def tasks() -> list[tuple[str, bytes]]:
    """One independent, complete truth table per instrument, indexed by input."""
    return [(name, _make(f, i)) for f, (name, _) in enumerate(_FAMILIES)
            for i in _Draw(0x2BC10 + f).perm(24)]
