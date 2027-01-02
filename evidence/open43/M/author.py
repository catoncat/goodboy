"""Frozen deterministic instrument specifications. Python 3.11+, standard library."""
from hashlib import sha256
from itertools import product

__all__ = ["tasks"]


def _order(family, i, tag, n):
    def key(j):
        return sha256(f"quartz/1/{family}/{i}/{tag}/{j}".encode("ascii")).digest()
    return sorted(range(n), key=key)


def _fold(i):
    # Independent parity checks with private pivots and shared information bits.
    n = (3, 4, 5, 6, 7, 8, 6, 7, 8, 7, 8, 8)[i % 12]
    k = min(n - 2, (2, 3, 2, 3, 4, 5, 2, 4, 3, 3, 5, 4)[i % 12])
    n, k = {12: (5, 3), 13: (6, 3), 14: (7, 2), 18: (8, 3)}.get(i, (n, k))
    m = n - k
    links = [0] * k
    for j in range(m):
        links[j % k] |= 1 << j
    for j in range(k):
        links[j] |= 1 << ((i + j * 3) % m)
        if i >= 12:
            links[j] |= 1 << ((j + 1) % m)

    def read(b):
        a, d = b[:2]
        u = sum(b[j] << j for j in range(m))
        p = (a, a ^ d, (u.bit_count() & 1), a ^ b[m-1])[i % 4]
        base = p + 2 * d
        s = sum((b[m+j] ^ ((u & mask).bit_count() & 1)) << j
                for j, mask in enumerate(links))
        hit = (s == 0 and (i != 0 or a == 1)) or (i >= 12 and k >= 3 and s == 3 and a == 1)
        step = (1, 2, 3 - 2 * d, 1 + a)[(i // 3) % 4]
        return base, (base + step * hit) % 4
    return n, read


def _scale(i):
    # Signed torque competes with total compression. Keep equal loads tied.
    n = (4, 5, 6, 7, 8, 6, 7, 8, 7, 8, 8, 8)[i % 12]
    cut = n // 2 + int(i % 5 == 3)
    weights = [1 + (j < (i * 3 % (n-1))) for j in _order("B", i, "mass", n)]
    if i == 0:
        weights[0] = 2
    if i >= 12:
        weights[i % n] = 3
    sums = [sum(w * v for w, v in zip(weights, b)) for b in product((0, 1), repeat=n)]
    target = (0.08, 0.16, 0.23, 0.12, 0.055)[i % 5]
    limit = min(sorted(set(sums)),
                key=lambda t: abs(sum(s >= t for s in sums) - len(sums) * target))

    def read(b):
        l = sum(w * v for w, v in zip(weights[:cut], b[:cut]))
        r = sum(w * v for w, v in zip(weights[cut:], b[cut:]))
        t = l - r + (i % 3) - 1
        base = (int(t >= -1) + int(t >= 0) + int(t >= 2),
                min(abs(t), 3), t % 4, min(3, max(0, (t + 3) // 2)))[i % 4]
        h = l + r - limit
        slip = (1, 1 + h % 3, 1 + (l < r), 3 - h % 3)[(i // 4) % 4]
        return base, (base + slip * (h >= 0)) % 4
    return n, read


# Each tuple specifies the two feeds and the series of banks in the tie line.
_NETS = (
    "d d d", "d d dd", "d d dp", "d s dd", "p s dd", "d p ddp",
    "d d dddd", "d s dv", "p p ddd", "d v ddd", "s s dp", "d t dt",
    "d d ddpp", "d s ddt", "d p ddv", "d t ddd", "p s dddd", "p p dt",
    "s s dv", "s v ddd", "p t dp", "v t dd", "d v pp", "t t dd",
)


def _tie(i):
    a, b, line = _NETS[i].split()
    widths = dict(d=1, p=2, s=2, t=3, v=3)
    n = sum(widths[c] for c in a + b + line)

    def read(bits):
        stream = iter(bits)

        def bank(c):
            x = next(stream)
            if c == "d":
                return x
            y = next(stream)
            if c == "p":
                return x | y
            if c == "s":
                return x & y
            z = next(stream)
            return (x | y) & z if c == "t" else int(x + y + z >= 2)

        l, r = bank(a), bank(b)
        base = l + 2 * r
        bridge = all(bank(c) for c in line)
        return base, 3 if bridge and base else base
    return n, read


def _ring(i):
    # Local, reflection-even measurements, plus a directional cyclic motif.
    n = (4, 5, 6, 7, 8, 7, 8, 8, 7, 8, 8, 8)[i % 12]
    if i == 12:
        n = 8
    w = max(min(n, 5), n - (i // 4) % 4)
    if i in (13, 14, 15):
        w = n
    candidates = []
    for v in range(1, 2 ** w - 1):
        s = format(v, f"0{w}b")
        if s.count("1") < 2 or s.count("0") < 2:
            continue
        if n >= 6 and (s == s[::-1] or (w == n and s[::-1] in s+s)):
            continue
        candidates.append(s)
    word = candidates[_order("D", i, "word", len(candidates))[0]]

    def read(b):
        edges = sum(b[j] ^ b[j-1] for j in range(n)) // 2
        ones = sum(b)
        lone = sum(b[j-1] != b[j] == b[j-2] for j in range(n))
        base = (edges, ones - edges, lone, ones + 2 * edges)[(i + int(13 <= i <= 15)) % 4] % 4
        s = ''.join(map(str, b))
        count = (s + s[:w-1])
        hits = sum(count.startswith(word, j) for j in range(n))
        return base, (base + (1 + (i + hits) % 3) * (hits > 0)) % 4
    return n, read


def _rows():
    for name, build in zip(("A", "B", "C", "D"), (_fold, _scale, _tie, _ring)):
        for i in range(24):
            n, read = build(i)
            pins = _order(name, i, "pins", 8)[:n]
            flip = _order(name, i, "flip", 256)[0]
            palette = _order(name, i, "labels", 4)
            raw = [read(b) for b in product((0, 1), repeat=n)]
            base, full = bytearray(), bytearray()
            for x in range(256):
                y = x ^ flip
                j = 0
                for pin in pins:
                    j = 2*j + ((y >> pin) & 1)
                u, v = raw[j]
                base.append(palette[u])
                full.append(palette[v])
            yield name, bytes(full), bytes(base), n


def tasks() -> list[tuple[str, bytes]]:
    return [(name, full) for name, full, _, _ in _rows()]


def _validate():
    from collections import Counter
    pairs = tasks()
    rows = list(_rows())
    assert type(pairs) is list and len(pairs) == 96
    assert all(type(p) is tuple and len(p) == 2 for p in pairs)
    assert pairs == [(f, t) for f, t, _, _ in rows] == tasks()
    assert Counter(f for f, t in pairs) == dict.fromkeys("ABCD", 24)
    assert len({t for f, t in pairs}) == 96
    signatures, stats = set(), []
    for f, t, base, n in rows:
        assert type(f) is str and f.isascii() and f.isalnum()
        assert type(t) is bytes and len(t) == 256 and set(t) == {0, 1, 2, 3}
        edges = sorted(sum(t[x] != t[x ^ (1 << j)] for x in range(256))
                       for j in range(8))
        used = sum(e > 0 for e in edges)
        assert 3 <= used == n <= 8
        hist = sorted(Counter(t).values())
        signatures.add((tuple(hist), tuple(edges)))
        delta = sum(a != b for a, b in zip(t, base))
        assert 1 < delta <= 72
        stats.append((f, used, delta))
    assert len(signatures) == 96
    assert 60 <= sum(n >= 5 for f, n, d in stats) < 96
    print("PASS  96 unique tables / 96 unique invariant signatures / repeated calls equal")
    print("PASS  4 x 24 / bytes of length 256 / each table uses all four labels")
    print("group   N   n3  n4  n5  n6  n7  n8   n>=5   minD maxD  D<=16 D<=32")
    for name in ("A", "B", "C", "D", "all"):
        part = [(n, d) for f, n, d in stats if name in (f, "all")]
        ns, ds = zip(*part)
        counts = ''.join(f"{ns.count(n):4}" for n in range(3, 9))
        print(f"{name:5}{len(ns):4} {counts}{sum(n >= 5 for n in ns):7}"
              f"{min(ds):7}{max(ds):5}{sum(d <= 16 for d in ds):7}{sum(d <= 32 for d in ds):6}")
    print("SHA256 of concatenated (ASCII family byte + table) records")
    print(sha256(b"".join(f.encode("ascii") + t for f, t in pairs)).hexdigest())


if __name__ == "__main__":
    _validate()
