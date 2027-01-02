"""Three fixed black-box transition systems. Only step is public."""

__all__ = ("step",)

# Input wiring, first shear, translation, second shear.
_LOOM = (
    ((2, 5, 1, 3, 0, 4), (2, 5, 3), (4, 1, 6), (1, 4, 2)),
    ((4, 0, 3, 1, 5, 2), (6, 3, 1), (2, 5, 0), (5, 2, 3)),
    ((1, 3, 5, 0, 2, 4), (3, 4, 6), (1, 0, 3), (2, 6, 1)),
    ((5, 2, 0, 4, 1, 3), (4, 2, 5), (0, 6, 2), (6, 3, 4)),
    ((3, 4, 1, 5, 2, 0), (1, 6, 2), (5, 3, 1), (4, 1, 5)),
)

# Each row gives the source position of each output and a relabelling.
_MASKS = (
    ((3, 4, 5, 0, 1, 2), (5, 3, 6, 1, 4, 0, 2)),
    ((2, 4, 3, 0, 5, 1), (2, 6, 4, 1, 0, 5, 3)),
    ((5, 2, 4, 1, 0, 3), (3, 5, 0, 6, 2, 4, 1)),
    ((1, 3, 0, 4, 5, 2), (6, 2, 3, 4, 1, 0, 5)),
    ((4, 0, 5, 2, 1, 3), (1, 4, 6, 0, 2, 5, 3)),
)

# Wiring for the two banks, substitution, neighbour coefficient, drift.
_TIDE = (
    ((1, 2, 0, 5, 3, 4), (4, 1, 5, 0, 6, 2, 3), 2, 3),
    ((2, 0, 1, 4, 3, 5), (2, 6, 3, 5, 1, 4, 0), 5, 1),
    ((0, 2, 1, 3, 5, 4), (6, 3, 0, 2, 5, 1, 4), 3, 6),
    ((2, 1, 0, 4, 5, 3), (1, 5, 2, 6, 0, 3, 4), 6, 2),
    ((1, 0, 2, 5, 4, 3), (3, 0, 6, 1, 4, 5, 2), 4, 5),
)


def step(world, state, a):
    """Apply action a (0..4) to a six-tuple over 0..6 in world 0, 1 or 2."""
    if not 0 <= a < 5:
        raise ValueError("action must be in 0..4")
    if world == 0:
        (i, j, k, l, m, n), (b, c, d), (e, f, g), (h, t, u) = _LOOM[a]
        y, w, v = state[j], state[l], state[n]
        p = (state[i] + b*y + e) % 7
        q = (state[k] + c*w + f) % 7
        r = (state[m] + d*v + g) % 7
        return p, (y + h*q) % 7, q, (w + t*r) % 7, r, (v + u*p) % 7
    if world == 1:
        (i, j, k, l, m, n), s = _MASKS[a]
        return (s[state[i]], s[state[j]], s[state[k]],
                s[state[l]], s[state[m]], s[state[n]])
    if world == 2:
        (i, j, k, l, m, n), s, b, d = _TIDE[a]
        x, y, z = state[l], state[m], state[n]
        return (x, y, z,
                (state[i] + s[(x + b*y) % 7] + d*y) % 7,
                (state[j] + s[(y + b*z) % 7] + d*z + 1) % 7,
                (state[k] + s[(z + b*x) % 7] + d*x + 4) % 7)
    raise ValueError("world must be in 0..2")
