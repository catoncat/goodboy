"""Frozen eight-switch instruments. Only tasks() is part of the interface."""
from hashlib import shake_256

__all__ = ["tasks"]


def _council(n, mode, draw):
    # Two blocs publish one verdict each. Exceptional appeals alter a verdict.
    a = max(2, min(n - 2, n // 2 + draw(3) - 1))
    b = n - a
    u, v = 1 + draw(a), 1 + draw(b)
    side = draw(2)

    def read(x):
        p = sum(x[:a])
        q = sum(x[a:])
        left, right = int(p >= u), int(q >= v)
        normal = 2 * left + right
        if mode == 0:  # an absolute veto or a unanimous endorsement
            if p == side * a:
                right = side
        elif mode == 1:  # at the two pivotal margins the chairs can intervene
            if p == u - 1 + side and q == v - side and x[0] != x[a]:
                left, right = right, left
        elif mode == 2:  # transfer excess votes to rescue a narrow loss
            if p == u - 1 and q >= v + side:
                left = 1
            elif q == v - 1 and p >= u + 1 - side:
                right = 1
        else:  # a dissenting chair can appeal to the other bloc
            if x[0] != left and right != left and q in (0, b):
                left = right
            elif x[a] != right and left != right and p == side * a:
                right = left
        return normal, 2 * left + right
    return read


def _dial(n, mode, draw):
    # Four sectors, with a fine scale below the visible graduation.
    size = 1 << (n - 2)
    width = 1 + 2 * draw(max(1, size // 8))
    offset = draw(4)
    split = 1 + draw(n - 3)
    unit = 1 << split
    reflected = draw(2)

    def read(x):
        q = 2 * x[-1] + x[-2]
        f = sum(z << i for i, z in enumerate(x[:-2]))
        if reflected:
            f ^= f >> 1
        sector = (q + offset) % 4
        if mode == 0:
            step = int(f + width >= size)
        elif mode == 1:  # backlash at either end, according to sector
            step = -int(f < width) if sector & 1 else int(f >= size - width)
        elif mode == 2:  # variable tooth width
            step = int(f + width * (1 + (sector == 0)) >= size) if sector != 2 else 0
        else:  # two unequal scales drive a differential
            gap = (f % unit) * (size // unit) - (f // unit) * unit
            step = int(gap >= width) - int(gap <= width - size)
        return q, (q + step) % 4
    return read


def _track(n, mode, draw):
    # A sliding detector on a wire. An event's position can affect its code.
    length = min(n, 3 + draw(min(n - 2, 4)))
    pattern = draw(1 << length)
    loop = draw(2)
    shift = draw(n)
    delta = 1 + draw(3)
    mask = (1 << length) - 1

    def read(x):
        a, b, c, d = x[0], x[1], x[-2], x[-1]
        if mode == 0:
            normal = 2 * a + d
        elif mode == 1:
            normal = 2 * (a ^ b) + (c ^ d)
        elif mode == 2:
            normal = 2 * (a | b) + (c & d)
        else:
            normal = 2 * a + (b ^ d)
        y = x[shift:] + x[:shift]
        if loop:
            y += y[:length - 1]
        word = count = change = 0
        for i, bit in enumerate(y):
            word = ((word << 1) | bit) & mask
            if i + 1 >= length and word == pattern:
                count += 1
                change = delta if mode < 2 else 1 + (delta + i + count) % 3
        return normal, normal ^ change
    return read


def _relay(n, mode, draw):
    # Overlapping parity lines feed a coincidence relay.
    k = 2 + draw(min(4, n - 2))
    lines = [1 + draw((1 << n) - 1) for _ in range(3)]
    # Distinct pivots make the k checks independent over GF(2).
    checks = [(1 << i) | ((1 + draw((1 << (n-k)) - 1)) << k)
              for i in range(k)]
    key = draw(1 << k)
    delta = 1 + draw(3)

    def read(x):
        w = sum(z << i for i, z in enumerate(x))
        a, b, c = ((w & m).bit_count() & 1 for m in lines)
        normal = 2 * a + b
        if mode == 1:
            normal ^= a & c
        elif mode == 2:
            normal ^= 2 * (b & c)
        elif mode == 3:
            normal = (normal + c) % 4
        hit = all(((w & m).bit_count() ^ (key >> i)) & 1 == 0
                  for i, m in enumerate(checks))
        return normal, normal ^ (delta if hit else 0)
    return read


_FAMILIES = (_council, _dial, _track, _relay)
_COUNTS = (4,) * 2 + (5,) * 3 + (6,) * 5 + (7,) * 6 + (8,) * 8
_SEEDS = (
    (0, 0, 4, 0, 0, 1, 12, 0, 4, 0, 4, 0, 2, 1, 15, 3, 7, 1, 6, 6, 14, 0, 10, 12),
    (0, 2, 0, 1, 0, 0, 0, 3, 0, 0, 0, 2, 0, 0, 2, 13, 2, 19, 0, 17, 0, 7, 0, 1),
    (1, 0, 1, 1, 0, 1, 1, 2, 0, 3, 0, 1, 1, 0, 1, 0, 0, 10, 0, 1, 6, 4, 4, 3),
    (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2),
)


def _instrument(family, slot, seed):
    n = _COUNTS[slot]
    stream = iter(shake_256(f"glass/{family}/{slot}/{seed}".encode("ascii")).digest(128))

    def draw(limit):
        return ((next(stream) << 8) | next(stream)) % limit

    rule = _FAMILIES[family](n, slot % 4, draw)
    pins = list(range(8))
    labels = list(range(4))
    for seq in (pins, labels):
        for i in range(len(seq) - 1, 0, -1):
            j = draw(i + 1)
            seq[i], seq[j] = seq[j], seq[i]
    pins = pins[:n]
    invert = draw(256)
    guess = bytearray()
    actual = bytearray()
    for x in range(256):
        bits = tuple(((x ^ invert) >> i) & 1 for i in pins)
        base, value = rule(bits)
        guess.append(labels[base])
        actual.append(labels[value])
    return bytes(guess), bytes(actual)


def tasks() -> list[tuple[str, bytes]]:
    """Return independent tables in increasing input order, with family IDs."""
    return [(f"Q{f+1}", _instrument(f, i, _SEEDS[f][i])[1])
            for f, i in _order()]


def _order():
    return sorted(((f, i) for f in range(4) for i in range(24)),
                  key=lambda p: shake_256(bytes(p)).digest(12))


def _validate():
    from collections import Counter
    from hashlib import sha256

    data = tasks()
    assert len(data) == 96 and data == tasks()
    assert len({t for _, t in data}) == len(data)
    assert Counter(f for f, _ in data) == {f"Q{i}": 24 for i in range(1, 5)}
    signatures = set()
    counts = Counter()
    errors = []
    minimum = 256
    digest = sha256()
    for (name, t), (f, i) in zip(data, _order(), strict=True):
        assert type(t) is bytes and len(t) == 256 and set(t) == set(range(4))
        assert name == f"Q{f+1}"
        digest.update(name.encode("ascii") + b"\0" + t)
        hist = tuple(sorted(Counter(t).values()))
        minimum = min(minimum, hist[0])
        edges = tuple(sorted(sum(t[x] != t[x | bit] for x in range(256)
                                 if not x & bit) for bit in (1 << j for j in range(8))))
        active = 8 - edges.count(0)
        assert active == _COUNTS[i]
        counts[active] += 1
        signatures.add((hist, edges))
        base, full = _instrument(f, i, _SEEDS[f][i])
        assert full == t
        errors.append(sum(a != b for a, b in zip(base, t, strict=True)))
    assert len(signatures) == 96 and minimum >= 8
    assert sum(counts[n] for n in range(5, 9)) >= 60 and counts[4] > 0
    assert min(errors) >= 8 and max(errors) <= 64
    print("PASS  4 families x 24 = 96 distinct tables, repeated generation identical")
    print("PASS  256 bytes each, all four codes present, minimum frequency =", minimum)
    print("PASS  essential switches -> tables", dict(sorted(counts.items())))
    print("PASS  96 distinct (sorted histograms, sorted flip counts)")
    print("PASS  disagreements with simplified mechanism -> tables", dict(sorted(Counter(errors).items())))
    print("SHA256 of ordered (ASCII family + NUL + table) records", digest.hexdigest())


if __name__ == "__main__":
    _validate()
