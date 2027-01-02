"""Frozen instrument specifications. No observations or training state required."""

from itertools import product
from random import Random


# Rows are mechanisms. Columns are separate instruments, not training examples.
_WIDTHS = ((3, 5, 7, 8), (4, 6, 7, 8), (5, 6, 7, 8),
           (5, 6, 8, 7), (6, 7, 5, 8), (8, 6, 7, 8))


class _Draw:
    """Use only the stable Random.random stream and explicit Fisher-Yates."""

    def __init__(self, seed):
        self.unit = Random(seed).random

    def pick(self, n):
        return int(self.unit() * n)

    def perm(self, n):
        p = list(range(n))
        for i in range(n - 1, 0, -1):
            j = self.pick(i + 1)
            p[i], p[j] = p[j], p[i]
        return p


def _strain(n, m, r):
    # Each coupling prefers agreement or disagreement. A pin is a coupling
    # to a fixed boundary. The detector need not increase with strain.
    path = [(i - 1, i) for i in range(1, n)]
    ring = path + [(n - 1, 0)]
    if m == 0:
        edges = path
    elif m == 1:
        edges = ring
    elif m == 2:
        edges = [(0, i) for i in range(1, n)] + [(1, 2), (3, 4)]
    elif m == 3:
        edges = [(r.pick(i), i) for i in range(1, n)]
    elif m == 4:
        edges = [(i, i + 2) for i in range(n - 2)]
        edges += [(i, i + 1) for i in range(0, n - 1, 2)]
    else:
        edges = ring + [(i, i + n // 2) for i in range(n // 2)]
    if m not in (1, 4):
        edges.append((0, n))
    if m in (2, 3, 5):
        edges.append((n - 1, n))
    bonds = [(a, b, r.pick(2), 1 + r.pick(2)) for a, b in edges]
    total = sum(w for _, _, _, w in bonds)

    def read(x):
        y = x + (0,)
        e = sum(w * (y[a] ^ y[b] ^ s) for a, b, s, w in bonds)
        if m in (0, 2):
            return min(3, max(0, e - (total - 3) // 2))
        if m in (1, 3):
            return e % 4
        if m == 4:
            return min(3, abs(2 * e - total) // 2)
        return (0, 1, 2, 3, 2, 1)[e % 6]

    return read


def _relay(n, m, r):
    # Conditional transport of a single token. Index is incoming port,
    # value is outgoing port. A bypass does nothing.
    wiring = []
    for i in range(n):
        a, b, c, d = r.perm(4)
        p = list(range(4))
        if m == 0:
            step = 1 + r.pick(3)
            p = [(v + step) % 4 for v in p]
        elif m == 1:
            p[a], p[b] = b, a
        elif m == 2:
            p[a], p[b], p[c] = b, c, a
        elif m == 3:
            # Discrete mirror and oriented quarter turns.
            p = [(a - v) % 4 if i % 2 else (v + (b | 1)) % 4 for v in p]
        elif m == 4:
            if i % 3 == 1:
                p[a], p[b] = c, d
            else:
                p = r.perm(4)
        else:
            # Split for one stage, collide at the next.
            if i % 2:
                p[a] = b
            else:
                p[a], p[b], p[c], p[d] = b, c, d, a
        wiring.append(p)

    def read(x):
        state = 0
        for bit, p in zip(x, wiring):
            if bit:
                state = p[state]
        return state

    return read


def _race(n, m, r):
    # Four competing channels, with fixed priority on exact ties.
    # The score signs are given by four distinct reference configurations.
    sites = []
    while len(sites) < 4:
        site = tuple(r.pick(2) for _ in range(n))
        if site not in sites:
            sites.append(site)
    weights = [1 + r.pick(3) for _ in range(n)]
    group = [r.perm(n)[:2] for _ in range(4)]
    offset = [r.pick(3) for _ in range(4)]
    target = [1 + r.pick(max(1, n // 2)) for _ in range(4)]

    def read(x):
        scores = []
        for k, ref in enumerate(sites):
            miss = [a ^ b for a, b in zip(x, ref)]
            a, b = group[k]
            if m == 0:
                cost = sum(miss)
            elif m == 1:
                cost = sum(w * z for w, z in zip(weights, miss))
            elif m == 2:
                cost = sum(miss) + (n if miss[a] and miss[b] else 0)
            elif m == 3:
                cost = 2 * abs(sum(miss) - target[k]) + offset[k]
            elif m == 4:
                # Bottleneck over the two banks, then total loss.
                cost = (n + 1) * max(sum(miss[::2]), sum(miss[1::2])) + sum(miss)
            else:
                # Saturating compensation for a simultaneous match.
                cost = 2 * sum(miss) + offset[k] - 3 * (1 - (miss[a] | miss[b]))
            scores.append(cost)
        return scores.index(min(scores))

    return read


def _patch(n, m, r):
    # A background response and localized departures from it. Coefficients
    # are in Z/4, except that mode 1 combines two binary readout lines.
    w = [1 + r.pick(3) for _ in range(n)]
    v = [1 + r.pick(3) for _ in range(n)]
    t = r.perm(n)
    a, b, c, d, e = (t + t)[:5]  # Small controls share a contact.
    delta = 1 + r.pick(3)
    span = min(n - 1, 3 + r.pick(3))

    def read(x):
        base = sum(i * j for i, j in zip(w, x)) % 4
        if m == 0:
            return (base + delta * x[a] * x[b] + 2 * x[c] * x[d]) % 4
        if m == 1:
            z = 0
            for i, h in enumerate(x):
                if h:
                    z ^= w[i]
            return z ^ (x[a] & x[b]) ^ (2 * (x[c] & x[d] & x[e]))
        if m == 2:
            return (base + delta * all(x[j] for j in t[:span])) % 4
        if m == 3:
            # A selector changes the set of live contacts.
            arm = t[1::2] if x[a] else t[2::2]
            return (2 * x[a] + sum(w[j] * x[j] for j in arm)) % 4
        if m == 4:
            if x[a] != x[b]:
                return base
            return sum(i * j for i, j in zip(v, x)) % 4
        # The single exceptional local configuration is real and repeatable.
        return (base + delta * (sum(x) == 0)) % 4

    return read


_FAMILIES = (("A", _strain), ("B", _relay), ("C", _race), ("D", _patch))


def _complete(table, n):
    if min(table.count(j) for j in range(4)) * 64 < len(table):
        return False
    if max(table.count(j) for j in range(4)) * 4 > 3 * len(table):
        return False
    return all(any(y != table[i ^ (1 << k)] for i, y in enumerate(table))
               for k in range(n))


def _make(family, mode, slot):
    n = _WIDTHS[mode][slot]
    build = _FAMILIES[family][1]
    seed = 0x317B2A00 + 24 * family + 4 * mode + slot
    r = _Draw(seed)
    # Exact rejection checks on the small local cube, independent per task.
    for _ in range(1024):
        read = build(n, mode, r)
        local = bytes(map(read, product((0, 1), repeat=n)))
        if _complete(local, n):
            break
    else:
        raise RuntimeError("no admissible instance")
    pins = r.perm(8)[:n]
    mask = r.pick(1 << n)
    labels = r.perm(4)
    out = bytearray()
    for x in range(256):
        index = 0
        for pin in pins:
            index = (index << 1) | ((x >> pin) & 1)
        out.append(labels[local[index ^ mask]])
    return bytes(out)


def tasks() -> list[tuple[str, bytes]]:
    """Return fresh (family, complete readout in ascending input order) pairs."""
    return [(name, _make(f, m, s)) for f, (name, _) in enumerate(_FAMILIES)
            for m in range(6) for s in range(4)]


def _validate():
    from collections import Counter
    from hashlib import sha256
    from re import fullmatch

    rows = tasks()
    assert type(rows) is list and len(rows) == 96 and rows == tasks()
    assert all(type(row) is tuple and len(row) == 2 for row in rows)
    counts = Counter(name for name, _ in rows)
    assert len(counts) == 4 and set(counts.values()) == {24}
    assert len({table for _, table in rows}) == len(rows)
    widths = Counter()
    fingerprints = set()
    sizes = []
    digest = sha256()
    for name, table in rows:
        assert type(name) is str and fullmatch(r'[A-Za-z0-9_]+', name)
        assert type(table) is bytes and len(table) == 256
        assert set(table) == {0, 1, 2, 3}
        hist = tuple(sorted(table.count(v) for v in range(4)))
        sizes.extend(hist)
        # For each displacement count unordered pairs with unequal outputs.
        def spectrum(weight):
            return tuple(sorted(
                sum(table[x] != table[x ^ d] for x in range(256) if x < (x ^ d))
                for d in range(1, 256) if d.bit_count() == weight))

        one = spectrum(1)
        widths[8 - one.count(0)] += 1
        fingerprints.add((hist, one, spectrum(2)))
        digest.update(name.encode('ascii') + b'\0' + table)
    heavy = sum(widths[k] for k in range(5, 9))
    assert heavy >= 60 and 0 < len(rows) - heavy <= 12
    assert len(fingerprints) == len(rows)
    print("PASS  identical repeated generation, API types, names, lengths and values")
    print("Family counts", dict(sorted(counts.items())))
    print("Distinct complete tables", len(rows))
    print("Distinct invariant signatures", len(fingerprints))
    print("Exact support size -> count", dict(sorted(widths.items())))
    print("Support 5..8", heavy, "  smaller controls", len(rows) - heavy)
    print("Per-table output multiplicity range", min(sizes), max(sizes))
    print("SHA-256 of ordered rows", digest.hexdigest())


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit("Run without -O to enable validation.")
    _validate()
