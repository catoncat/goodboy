"""Fixed eight-switch benchmark. Bit 0 is the least significant bit."""
from itertools import combinations
from random import Random

_COUNTS = {"Dial": (8, 16, 24), "Weave": (0, 16, 32), "Patch": (0, 12, 36)}


def _dial(rng, k, index):
    # A cyclic sum. At least one odd step and one half-turn.
    steps = [rng.choice((1, 3)), 2] + [rng.randrange(1, 4) for _ in range(k - 2)]
    rng.shuffle(steps)
    start = rng.randrange(4)
    return bytes((start + sum(w for j, w in enumerate(steps) if x >> j & 1)) % 4
                 for x in range(1 << k))


def _weave(rng, k, index):
    # Two binary quadratic forms. Each edge carries a nonzero two-bit mask.
    edges = [((1 << i) | (1 << j)) for i, j in combinations(range(k), 2)]
    for _ in range(128):
        if k == 3 and index < 2:
            base, linear, masks = 0, [0] * k, [1, 2, 3]
            rng.shuffle(masks)
        else:
            base = rng.randrange(4)
            linear = [rng.randrange(4) for _ in range(k)]
            masks = [rng.randrange(1, 4) for _ in edges]
        if len(set(masks)) < 2:
            continue
        terms = list(zip(edges, masks)) + [(1 << j, w) for j, w in enumerate(linear)]
        table = bytearray()
        for x in range(1 << k):
            y = base
            for bits, mask in terms:
                if x & bits == bits:
                    y ^= mask
            table.append(y)
        if len(set(table)) == 4:
            return bytes(table)
    raise RuntimeError("No suitable quadratic form")


def _patch(rng, k, index):
    # Four exceptional vertices. The two singleton labels have opposite parity.
    base = rng.randrange(4)
    if index < 2:
        base = 0
        pool = [x for x in range(1 << k) if bin(x).count("1") == 2]
        if k == 3:
            pool.append(7)
    else:
        pool = range(1 << k)
    a, b, c, d = rng.sample(pool, 4)
    repeat = base ^ rng.choice((1, 3))
    singles = sorted({0, 1, 2, 3} - {base, repeat})
    table = bytearray([base]) * (1 << k)
    table[a] = table[b] = repeat
    table[c], table[d] = singles
    return bytes(table)


def _expand(support, table):
    projection = [sum(((x >> bit) & 1) << j for j, bit in enumerate(support))
                  for x in range(256)]
    return bytes(table[v] for v in projection)


def tasks() -> list[tuple[str, bytes]]:
    """Return a fresh deterministic list, with no global RNG side effects."""
    rng = Random(0x4D6174685F3031)
    out = []
    for name, make in (("Dial", _dial), ("Weave", _weave), ("Patch", _patch)):
        for k, count in enumerate(_COUNTS[name], 2):
            supports = list(combinations(range(8), k))
            for i, subset in enumerate(rng.sample(supports, count)):
                order = list(subset)
                rng.shuffle(order)
                out.append((name, _expand(order, make(rng, k, i))))
    rng.shuffle(out)
    return out


def _check():
    import hashlib
    import re
    from collections import Counter

    rows = tasks()
    assert type(rows) is list and len(rows) == 144 and rows == tasks()
    assert len({t for _, t in rows}) == len(rows)
    counts, blind, seen, degrees = Counter(), Counter(), set(), Counter()
    digest = hashlib.sha256()
    for row in rows:
        assert type(row) is tuple and len(row) == 2
        name, t = row
        assert type(name) is str and re.fullmatch(r"[A-Za-z0-9_]{1,16}", name)
        assert type(t) is bytes and len(t) == 256 and set(t) == set(range(4))
        # Measure all 1,024 undirected edges independently of generation.
        support = tuple(j for j in range(8) if
                        sum(t[x] != t[x ^ (1 << j)] for x in range(256)
                            if not (x >> j & 1)) > 0)
        k = len(support)
        assert 2 <= k <= 4 and (name, support) not in seen
        seen.add((name, support))
        counts[name, k] += 1
        # Algebraic degree of the low output bit, using the full cube.
        coef = [v & 1 for v in t]
        for j in range(8):
            for x in range(256):
                if x & (1 << j):
                    coef[x] ^= coef[x ^ (1 << j)]
        degree = max(bin(x).count("1") for x, v in enumerate(coef) if v)
        assert degree == {"Dial": 1, "Weave": 2, "Patch": k}[name]
        degrees[name, degree] += 1
        if name == "Dial":
            assert all(t[x] == (t[0] + sum(t[1 << j] - t[0] for j in support
                                           if x >> j & 1)) % 4 for x in range(256))
            assert any(t[1 << j] - t[0] in (-2, 2) for j in support)
        elif name == "Weave":
            assert all(t[0] ^ t[1 << a] ^ t[1 << b] ^ t[(1 << a) | (1 << b)]
                       for a, b in combinations(support, 2))
        else:
            scale = 256 >> k
            assert sorted(Counter(t).values()) == [scale, scale, 2*scale, 256-4*scale]
        if t[0] == 0 and all(t[1 << j] == 0 for j in range(8)):
            blind[name, k] += 1
        digest.update(name.encode("ascii") + b"\0" + t)
    assert set(name for name, _ in rows) == set(_COUNTS)
    for name, expected in _COUNTS.items():
        actual = tuple(counts[name, k] for k in range(2, 5))
        assert actual == expected and sum(actual) == 48
        if name != "Dial":
            assert blind[name, 3] >= 2
        print(f"{name:6} total=48  support(2,3,4)={actual}  "
              f"low_bit_degree(1,2,3,4)={tuple(degrees[name,d] for d in range(1,5))}")
    assert blind["Patch", 4] >= 2
    print("PASS 144 distinct tables, all four readings per table, 1024 edges checked per table")
    print("PASS distinct supports within each family, structural checks and counterexamples")
    print("PASS deterministic replay; SHA256 of concatenated name + NUL + table")
    print(digest.hexdigest())


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run self-check without -O")
    _check()
