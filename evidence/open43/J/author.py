"""Frozen, independent eight-switch instruments. No data files or solver."""
from random import Random

_WIDTHS = (3, 5, 6, 7, 8, 8, 4, 5, 6, 7, 7, 8,
           5, 5, 6, 6, 7, 8, 5, 6, 7, 7, 8, 8)


def _gauge(k, m, r):
    # A balance with four detents. Resolve tied loads as one indivisible group.
    w = [r.choice((1, 1, 2, 2, 3, 4)) for _ in range(k)]
    j = k // 2
    bias = r.choice((-2, -1, 0, 1, 2))
    def load(x):
        a = sum(w[i] for i in range(j) if x >> i & 1)
        b = sum(w[i] for i in range(j, k) if x >> i & 1)
        s = a + b
        if m == 0:
            return s
        if m == 1:
            return s - min(w[0], w[-1]) * (x & 1) * (x >> (k-1))
        if m == 2:
            return s + 2 * min(a, b)
        if m == 3:
            return abs(2 * (a - b) + bias)
        if m == 4:
            return s if s <= sum(w) * 2 // 3 else s - sum(w)
        return s if a < (sum(w[:j])+1)//2 else a - b + bias

    vals = list(map(load, range(1 << k)))
    levels = sorted(set(vals))
    if len(levels) < 4:
        return []
    cum = []
    total = 0
    for v in levels[:-1]:
        total += vals.count(v)
        cum.append(total)
    targets = r.choice(((20, 50, 80), (12, 40, 72), (26, 61, 86)))
    cuts = []
    first = 0
    for i, p in enumerate(targets):
        t = min(range(first, len(cum)-2+i),
                key=lambda z: abs(100*cum[z] - p*len(vals)))
        cuts.append(levels[t])
        first = t + 1
    return [sum(v > c for c in cuts) for v in vals]


def _relay(k, m, r):
    # Two address contacts route power to overlapping local circuits.
    d = k - 2
    order = list(range(d))
    r.shuffle(order)
    stride = r.choice((1, 2))
    paths = []
    for a in range(4):
        i = a * stride
        p, q, z = (order[(i+t) % d] for t in range(3))
        if m in (1, 4) and a & 1:
            p = order[0]
        paths.append((p, q, z, r.randrange(4)))
    def read(x):
        a, y = x & 3, x >> 2
        if m == 3:
            a ^= (y & 1) << 1
        if m == 5 and (y & 3) == 3:
            a = (a+1) % 4
        p, q, z, flip = paths[a]
        u, v, t = y >> p & 1, y >> q & 1, y >> z & 1
        if m == 1:
            v = v | t if a & 2 else v & t
        if m == 2:
            v ^= u & t
        if m == 4:
            u, v = (u & v) | (t & (u | v)), u ^ v
        return (u + 2*v) ^ flip
    return list(map(read, range(1 << k)))


def _loom(k, m, r):
    # Two parity threads. A local clasp can exchange or perturb their ends.
    cols = [1, 2] + [r.randrange(1, 4) for _ in range(k-2)]
    a, b = (sum(1 << i for i, c in enumerate(cols) if c & bit)
            for bit in (1, 2))
    clasp = sum(1 << i for i in r.sample(range(k), min(k, r.choice((2, 3)))))
    def read(x):
        u = (x & a).bit_count() & 1
        v = (x & b).bit_count() & 1
        n = (x & clasp).bit_count()
        if m == 1 and (x & clasp) == clasp:
            u, v = v, u
        if m == 2:
            u ^= n >= 2
        if m == 3 and n == 0:
            u, v = v, 1-u
        if m == 4:
            v ^= u & (x & 1)
        if m == 5 and n == 1:
            u, v = u ^ 1, v ^ u
        return u + 2*v
    return list(map(read, range(1 << k)))


def _shoal(k, m, r):
    # Energized vertices form islands in an unlabelled contact network.
    edges = [0] * k
    def join(i, j):
        edges[i] |= 1 << j
        edges[j] |= 1 << i
    for i in range(1, k):
        join(i, i-1 if m in (0, 2) else r.randrange(i))
    if m in (1, 5) or (m == 2 and k >= 6):
        join(k-1, 0)
    if m in (0, 3, 5) and k >= 5:
        join(*r.sample(range(k), 2))
    def read(x):
        sizes = []
        while x:
            todo = x & -x
            size = 0
            while todo:
                bit = todo & -todo
                x ^= bit
                todo = (todo | edges[bit.bit_length()-1]) & x
                size += 1
            sizes.append(size)
        big, n = max(sizes, default=0), len(sizes)
        lone = sizes.count(1)
        if m == 0:
            return min(3, max(0, big - (k >= 6)))
        if m == 1:
            return 2*(big >= (3 if k >= 5 else 2)) + (lone > 0)
        if m == 2:
            return 0 if n == 1 and big >= 3 else min(3, n)
        if m == 3:
            return 2*(big >= 3) + (n > 1)
        if m == 4:
            return min(3, sum(sizes)-n)
        return 2*(n >= 2) + (big & 1)
    return list(map(read, range(1 << k)))


_FAMILIES = (("Gauge", _gauge), ("Relay", _relay),
             ("Loom", _loom), ("Shoal", _shoal))


def _signature(t):
    # Invariant under signed input permutations and arbitrary output relabelling.
    counts = tuple(sorted(t.count(y) for y in range(4)))
    changes = []
    for i in range(8):
        delta = 1 << i
        changes.append(sum(y != t[x ^ delta] for x, y in enumerate(t)) // 2)
    pairs = []
    for i in range(8):
        for j in range(i):
            delta = (1 << i) | (1 << j)
            pairs.append(sum(y != t[x ^ delta] for x, y in enumerate(t)) // 2)
    return counts, tuple(sorted(changes)), tuple(sorted(pairs))


def tasks() -> list[tuple[str, bytes]]:
    result = []
    for f, (name, make) in enumerate(_FAMILIES):
        for i in Random(92047 + f).sample(range(24), 24):
            width = _WIDTHS[i]
            k = max(4, width) if name == "Relay" else width
            mode = (_WIDTHS[:i].count(width) + (width in (4, 6))) % 6
            r = Random(0xE3B75421 + f * 10000 + i)
            for _ in range(256):
                base = make(k, mode, r)
                if not base or min(base.count(y) for y in range(4))*32 < len(base):
                    continue
                if max(base.count(y) for y in range(4))*8 > len(base)*5:
                    continue
                pins = r.sample(range(8), k)
                flip = r.randrange(1 << k)
                names = r.sample(range(4), 4)
                table = bytes(names[base[flip ^ sum(((x >> p) & 1) << j
                                  for j, p in enumerate(pins))]] for x in range(256))
                key = _signature(table)
                if key[1].count(0) == 8-k:
                    result.append((name, table))
                    break
            else:
                raise RuntimeError((name, i, k, mode))
    return result
