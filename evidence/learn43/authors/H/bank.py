"""Deterministic held-out program bank. Import problems(split, seed)."""
from operator import add, sub, mul
from random import Random
from struct import Struct
from zlib import crc32

__all__ = ["problems"]


class _E(str):
    """Prefix terms. String conversion at the API boundary returns plain str."""
    def __add__(self, b):
        return _E(f"+{self}{b}")

    def __sub__(self, b):
        return _E(f"-{self}{b}")

    def __mul__(self, b):
        return _E(f"*{self}{b}")

    def __abs__(self):
        return _E(f"a{self}")


def _hi(a, b):
    return _E(f"m{a}{b}")


def _lo(a, b):
    return _E(f"n{a}{b}")


_X, _Y, _ONE = map(_E, "xy1")
_FIRST = (None, (_X - _Y) * abs(_X + 1) + _Y,
          _hi(_X * _Y, _X + _Y) - abs(_Y - 1))
_LABELS = (None, (
    "shift_product", "distance_sum", "order_sum", "weighted_gap",
    "factor_pair", "cross_terms", "nested_order", "square_sum",
    "offset_fold", "product_fold", "surface_order", "weighted_order",
    "separate_curves", "mixed_residual",
), (
    "product_order", "distance_order", "line_order", "surface_gap",
    "offset_product", "weighted_square", "order_pair", "square_order",
    "double_fold", "fold_order", "three_surfaces", "order_product",
    "curve_order", "weighted_fold",
))


def _draw(rng, split, k):
    def pick(*xs):
        return rng.choice(xs)

    u, v = pick((_X, _Y), (_Y, _X))
    s, t = pick(add, sub), pick(add, sub)
    r, q = pick((_hi, _lo), (_lo, _hi))

    def shift(w):
        return pick(w + 1, w - 1, _ONE - w)

    def mod(w):
        return pick(w, w, w + 1, w - 1, _ONE - w, abs(w), w + w)

    def base(w, z):
        return pick(shift(w), abs(w), w * w, w + w, _hi(w, z),
                    _lo(w, z), w + z, w - z, z - w, w * z)

    def line(w, z):
        return pick(w + z, w - z, z - w, w + w + z, w + w - z,
                    z - (w + w), w + abs(z), abs(w) - z, w - abs(z))

    def curve(w):
        return pick(abs(shift(w)), w * shift(w), w * abs(w), w * w * w,
                    r(w + w, _ONE - w), w * abs(shift(w)), abs(w) + shift(w),
                    abs(w + w - 1), t(w * w, shift(w)))

    if split == 1:
        if k == 0:
            return s(shift(u) * v, mod(pick(u, v)))
        if k == 1:
            return s(abs(t(u, mod(v))), mod(pick(u, v)))
        if k == 2:
            return s(r(mod(u), mod(v)), mod(pick(u, v)))
        if k == 3:
            return s(line(u, v) * abs(mod(u)), base(v, u))
        if k == 4:
            return s(u, mod(v)) * t(mod(u), mod(v))
        if k == 5:
            return s(mod(u) * v, mod(v) * pick(u, u * v, v, abs(u), shift(u)))
        if k == 6:
            return r(s(base(u, v), mod(v)), q(line(v, u), base(v, u)))
        if k == 7:
            f = line(u, v)
            return s(f * f, base(v, u))
        if k == 8:
            return s(abs(t(line(u, v), shift(v))), r(mod(u), v))
        if k == 9:
            return s(abs(t(u * v, base(u, v))), mod(v))
        if k == 10:
            return r(s(mod(u) * v, mod(v)), line(v, u))
        if k == 11:
            return r(mod(u), mod(v)) * s(u, mod(v))
        if k == 12:
            return s(curve(u), curve(v))
        return s(u * t(base(u, v), mod(v)), r(mod(v), pick(u, line(u, v))))

    if k == 0:
        return r(mod(u) * v, base(v, u))
    if k == 1:
        return pick(r(abs(s(mod(u), mod(v))), pick(u, v)),
                    r(abs(s(u, v)), base(u, v)), r(abs(s(u, mod(v))), mod(u)),
                    r(abs(mod(u)), t(mod(v), u)))
    if k == 2:
        return r(s(u, mod(v)), base(v, u))
    if k == 3:
        return s(r(u * v, line(u, v)), abs(shift(v)))
    if k == 4:
        return s(mod(u) * mod(v), r(shift(u), v))
    if k == 5:
        return s(u * u * r(mod(v), u), base(v, u))
    if k == 6:
        return s(r(mod(u), line(u, v)), q(mod(v), line(v, u)))
    if k == 7:
        return r(s(u * u, mod(v)), t(mod(u), v * v))
    if k == 8:
        return abs(s(abs(line(u, v)), t(mod(u), base(v, u))))
    if k == 9:
        return r(abs(s(u * v, mod(u))), t(base(v, u), mod(u)))
    if k == 10:
        return r(s(u * v, mod(v)), q(line(u, v), shift(v)))
    if k == 11:
        return r(u, shift(v)) * q(shift(u), mod(v))
    if k == 12:
        return r(curve(u), curve(v))
    return s(line(u, v), v * abs(t(mod(u), base(u, v))))


_GRID = tuple((x, y) for x in range(-3, 4) for y in range(-3, 4))
_LEAF = {"x": tuple(x for x, y in _GRID), "y": tuple(y for x, y in _GRID),
         "0": (0,) * 49, "1": (1,) * 49}
_OP = {"+": add, "-": sub, "*": mul, "m": max, "n": min}
_PACK = Struct("<49i").pack


def _simple():
    """All signatures realizable by at most two operators, including constants."""
    leaves = set(_LEAF.values())
    seen = set(leaves)
    for _ in range(2):
        prev = tuple(seen)
        for a in prev:
            seen.add(tuple(map(abs, a)))
            for b in leaves:
                for fn in _OP.values():
                    seen.add(tuple(map(fn, a, b)))
                seen.add(tuple(map(sub, b, a)))
    return frozenset(seen)


_SIMPLE = _simple()


def _active(a, b):
    # Each side has to win strictly at multiple points.
    return (sum(x > y for x, y in zip(a, b)) >= 7 and
            sum(x < y for x, y in zip(a, b)) >= 7)


def _signature(expr, split, easy):
    if len(expr) > 75 or not ("x" in expr and "y" in expr):
        return None
    ops = sum(c not in _LEAF for c in expr)
    if not (3 <= ops <= 4 if easy else 5 <= ops <= 9):
        return None
    stack = []
    subterms = set()
    for i in range(len(expr) - 1, -1, -1):
        c = expr[i]
        if c in _LEAF:
            stack.append((_LEAF[c], 28 if c in "xy" else int(c)))
            continue
        a, size = stack.pop()
        if c == "a":
            if not _active(a, _LEAF["0"]):
                return None
            values = tuple(map(abs, a))
        else:
            b, other = stack.pop()
            if c in "mn":
                if not _active(a, b):
                    return None
                size = max(size, other)
            elif c == "*":
                size *= other
            else:
                size += other
            values = tuple(map(_OP[c], a, b))
        if size >= 10**9 or values == a or (c != "a" and values == b):
            return None
        if min(values) == max(values):
            return None
        if i:
            subterms.add(values)
        stack.append((values, size))
    assert len(stack) == 1
    sig = stack[0][0]
    if sig in _SIMPLE or sig in subterms or len(set(sig)) < 7:
        return None
    if (crc32(_PACK(*sig)) & 1) + 1 != split:
        return None
    counts = {}
    for value in sig:
        counts[value] = counts.get(value, 0) + 1
        if counts[value] > 15:
            return None
    if sum(sig[i] != sig[i + 7] for i in range(42)) < 15:
        return None
    if sum(sig[i] != sig[i + 1] for i in range(48) if i % 7 != 6) < 15:
        return None
    return sig


def problems(split, seed):
    """Return 140 (category, prefix_expression) pairs for split 1 or 2."""
    if type(split) is not int or split not in (1, 2):
        raise ValueError("split must be 1 or 2")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be an unsigned 32-bit integer")
    rng = Random((split << 32) | seed)
    labels = _LABELS[split]
    first = _FIRST[split]
    sig = _signature(first, split, False)
    assert sig is not None
    seen = {sig}
    result = [(labels[3], str(first))]
    for block in range(10):
        order = list(range(len(labels)))
        if block == 0:
            order.remove(3)
        rng.shuffle(order)
        for k in order:
            for _ in range(1024):
                expr = _draw(rng, split, k)
                sig = _signature(expr, split, k < 3)
                if sig is not None and sig not in seen:
                    seen.add(sig)
                    result.append((labels[k], str(expr)))
                    break
            else:
                # A verified deterministic reserve bounds work for every seed.
                if seed != 0:
                    return problems(split, 0)
                raise RuntimeError("reserve generation failed")
    return result
