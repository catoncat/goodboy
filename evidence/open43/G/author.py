"""Frozen, independent eight-switch instruments. Only tasks() is public."""

__all__ = ["tasks"]


def _shuffle(n, seed):
    """Fisher-Yates with a fixed integer stream, independent of Python's RNG."""
    a = list(range(n))
    for k in range(n - 1, 0, -1):
        seed ^= (seed << 13) & 0xffffffff
        seed ^= seed >> 17
        seed ^= (seed << 5) & 0xffffffff
        j = seed % (k + 1)
        a[k], a[j] = a[j], a[k]
    return a


def _contour(b, m, t):
    """Level sets on a cube, with different notions of distance and boundary."""
    n = len(b)
    w = sum(b)
    if m == 0:
        # Avalanche staircase. One contact carries an extra unit of mass.
        h = w + b[t % n]
        return sum(2*h >= n+1+d for d in (-3, 0, 3))
    if m == 1:
        # A saddle: the two arms can separately overload.
        a = sum(b[::2])
        c = sum(b[1::2])
        return (2*a + c >= (3*n+2)//4) + 2*(2*c - a >= n//4)
    if m == 2:
        # The interior and exterior of a hollow layer conduct alike.
        r = abs(2*w - n)
        return (r >= 3) + 2*(w + b[0] - b[-1] > n//2)
    if m == 3:
        # Winner of a weighted race to four corners. Fixed priority at a tie.
        return min(range(4), key=lambda j: sum(
            (1 + (i == t)) * (v ^ ((j & (1+i%3)).bit_count() & 1))
            for i, v in enumerate(b)))
    if m == 4:
        # Piecewise planar boundary with a small reversed facet.
        h = w + b[1] + b[2] - b[-1]
        q = (h >= n//2) + (h > n//2) + (h >= n//2+2)
        return 3-q if b[-1] and not b[0] and b[3] and not b[2] else q
    # Two offset wells: identify the nearer well and whether it is in range.
    k = 3 if n < 7 else 5
    a, c = sum(b[:k]), sum(b[k:])
    return (2*a > k) + 2*(min(a, k-a) + c > (n-2)//2)


def _loom(b, m, t):
    """A binary material. Read local interfaces or the structure they form."""
    n = len(b)
    w = sum(b)
    if m == 0:
        # Open strand: domain wall density and net phase.
        d = sum(x != y for x, y in zip(b, b[1:]))
        return (d >= n//2) + 2*(2*w >= n)
    if m == 1:
        # Maximal number of disjoint 11 dimers, plus an exposed end.
        free = packed = 0
        for v in b:
            if v and free:
                packed += 1
                free = 0
            else:
                free = v
        return 2*(packed > 0) + (free ^ b[0])
    if m == 2:
        # Alternating bond response on a ring with one missing bond type.
        return (w + sum((1 if i % 2 else -1)*b[i-1]*v
                        for i, v in enumerate(b) if i != t)) % 4
    if m == 3:
        # One simultaneous majority relaxation, then sense population and seam.
        c = [int(b[i-2]+b[i-1]+v >= 2) for i, v in enumerate(b)]
        return (2*sum(c) >= n) + 2*(c[0] ^ c[n//2])
    if m == 4:
        # Two competing motifs; each detector latches on its first hit.
        triplets = [(b[i-2], b[i-1], v) for i, v in enumerate(b)]
        return ((1, 0, 1) in triplets) + 2*((0, 1, 1) in triplets)
    # A ladder with frustrated rungs: parallel and diagonal bonds compete.
    d = sum(b[i] ^ b[i-2] for i in range(2, n))
    r = sum(x == y for x, y in zip(b[::2], b[1::2]))
    return (d >= (n-1)//2) + 2*(2*r + b[-1] > n//2)


def _ratchet(b, m, t):
    """An ordered pulse train. All internal state resets for each reading."""
    n = len(b)
    if m == 0:
        # The reversing gear changes the sense of all later strokes.
        q = 0
        for i, v in enumerate(b):
            if v:
                q = 1-q if i == n//2 else q+1
        return q % 4
    if m == 1:
        # A biased walk with hard stops, observed just after its last impulse.
        q = 1 + t % 2
        for i, v in enumerate(b):
            q = max(0, min(3, q + (2*v-1)*(1+(i == 1))))
        return q
    if m == 2:
        # A jam is remembered until a second attempt in the same direction.
        q, jam = 1, 0
        for v in b:
            h = q + 2*v - 1
            if 0 <= h <= 3:
                q, jam = h, 0
            elif jam:
                q, jam = h % 4, 0
            else:
                jam = 1
        return q
    if m == 3:
        # Most strokes commute. A pawl blocks one transition at a late stage.
        q = 0
        for i, v in enumerate(b):
            if v and not (i == n-2 and q % 4 == t):
                q += 1 + (i == 0)
        return q % 4
    if m == 4:
        # Signal and reference clocks. A pulse may exchange their phases.
        x, y = 0, 1
        for i, v in enumerate(b):
            if v:
                if i % 3 == 1:
                    x, y = y, x
                elif i % 3 == 2:
                    y ^= 1
                else:
                    x ^= 1
        return x + 2*y
    # First passage to a stop locks the position. Ties follow the last pulse.
    q = 0
    for v in b:
        q += 2*v - 1
        if abs(q) == 2 + (t % 2):
            return 3 if q > 0 else 0
    return 1 + (q > 0 or (q == 0 and b[-1]))


def _shunt(b, m, t):
    """Conditional wiring. Contacts can disappear or change roles in a branch."""
    n = len(b)
    if m == 0:
        # Select one of two overlapping pairs.
        i = (n-3)*b[0]
        return b[1+i] + 2*b[2+i] if n <= 5 else (
            sum(b[1+i:3+i]) % 2 + 2*(b[2+i] ^ (sum(b[3:-2]) % 2)))
    if m == 1:
        # Normally linear. A coincidence diverts only one output line.
        x = sum(b[::2]) % 2
        y = sum(b[1::2]) % 2
        return (x ^ all(b[:min(n-1, 3+t//2)])) + 2*y
    if m == 2:
        # A majority chooses which bank reports its count.
        s = sum(b[:3])
        arm = b[3::2] if s >= 2 else b[4::2]
        return (sum(arm) + 2*(s >= 2) + b[2]) % 4
    if m == 3:
        # Two address bits index a line and its opposite, inverting the return on 11.
        bank = b[2:]
        i = (b[0]+2*b[1]) % len(bank)
        opposite = bank[(i+len(bank)//2) % len(bank)]
        return bank[i] + 2*(opposite ^ (b[0] & b[1]))
    if m == 4:
        # Exchange buses on an address match only if the pilot bits disagree.
        x = sum(b[2::2]) % 2
        y = sum(b[3::2]) % 2
        return y+2*x if b[0] == b[1] and b[2] != b[3] else x+2*y
    # Priority overrides. The deepest branch is visible under a narrow prefix.
    q = b[-2] + 2*b[-1]
    for i in range(n-3, -1, -1):
        if b[i]:
            q = (i+t+2*b[-1]) % 4
    return q


_FAMILIES = (("Contour", _contour), ("Loom", _loom),
             ("Ratchet", _ratchet), ("Shunt", _shunt))
_WIDTHS = ((4, 5, 6, 8), (5, 6, 7, 8), (5, 6, 7, 8),
           (5, 6, 7, 8), (5, 6, 7, 8), (4, 5, 7, 8))


def _instrument(f, m, t):
    n = _WIDTHS[m][t]
    seed = ((1 + f*24 + 4*m + t) * 0x9e3779b9) & 0xffffffff
    pins = _shuffle(8, seed)[:n]
    levels = _shuffle(4, seed ^ 0xc47de183)
    invert = (seed >> 11) & 255
    name, rule = _FAMILIES[f]
    local = [levels[rule([(i >> j) & 1 for j in range(n)], m, t)]
             for i in range(1 << n)]
    return name, bytes(local[sum((((i ^ invert) >> p) & 1) << j
                                 for j, p in enumerate(pins))]
                       for i in range(256))


def tasks() -> list[tuple[str, bytes]]:
    """Return a new list, each table indexed directly by the input integer."""
    return [_instrument(f, m, t) for f in range(4)
            for m in range(6) for t in range(4)]


def _validate():
    from collections import Counter
    from hashlib import sha256
    from re import fullmatch

    data = tasks()
    assert isinstance(data, list) and len(data) == 96
    assert data == tasks()
    families = Counter()
    support = Counter()
    signatures = set()
    tables = set()
    digest = sha256()
    counts = []
    for item in data:
        assert type(item) is tuple and len(item) == 2
        name, y = item
        assert type(name) is str and fullmatch(r"[A-Za-z0-9_]{1,16}", name)
        assert type(y) is bytes and len(y) == 256 and set(y) == {0, 1, 2, 3}
        families[name] += 1
        tables.add(y)
        digest.update(name.encode("ascii") + b"\0" + y)
        edges = [0]*8
        degree = [0]*256
        for k in range(8):
            mask = 1 << k
            for i in range(256):
                j = i ^ mask
                if i < j and y[i] != y[j]:
                    edges[k] += 1
                    degree[i] += 1
                    degree[j] += 1
        support[sum(e > 0 for e in edges)] += 1
        hist = sorted(y.count(v) for v in range(4))
        counts.extend(hist)
        # All three multisets survive signed coordinate and color permutations.
        signatures.add((tuple(hist), tuple(sorted(edges)), tuple(sorted(degree))))
    assert sorted(families.values()) == [24]*4
    assert len(tables) == len(signatures) == 96
    assert sum(support[n] for n in range(5, 9)) >= 60
    assert 0 < sum(support[n] for n in range(5)) <= 12
    print("PASS  repeated tasks() identical, 96 valid (str, bytes) tuples")
    print("family sizes:", sorted(families.values()))
    print("table length: 256, each alphabet exactly {0, 1, 2, 3}")
    print("per-symbol counts across all tables: min", min(counts), "max", max(counts))
    print("distinct tables:", len(tables))
    print("distinct relabeling-invariant signatures:", len(signatures))
    print("essential inputs -> table count:", dict(sorted(support.items())))
    print("5-8 essential inputs:", sum(support[n] for n in range(5, 9)))
    print("ordered data sha256:", digest.hexdigest())


if __name__ == "__main__":
    _validate()
