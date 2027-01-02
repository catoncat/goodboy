"""Three deterministic operations on six base-seven digits. No external state."""

# A pair of triangular mixing stages. Each row holds a wiring, a gain
# and two offsets. The second stage reads the freshly mixed first half.
_MIX = (
    ((2, 5, 0, 4, 1, 3), 2, 1, 4),
    ((4, 0, 3, 1, 5, 2), 3, 5, 2),
    ((1, 3, 5, 2, 0, 4), 6, 3, 1),
    ((5, 2, 4, 0, 3, 1), 4, 2, 6),
    ((3, 4, 1, 5, 2, 0), 5, 4, 3),
)


def _mix(s, a):
    p, k, b, c = _MIX[a]
    u, v, w = s[p[0]], s[p[1]], s[p[2]]
    x, y, z = s[p[3]], s[p[4]], s[p[5]]
    u = (u + k*x - y + b) % 7
    v = (v + k*y + z - c) % 7
    w = (w + k*z + x + c) % 7
    return (u, v, w, (x + v - k*w) % 7,
            (y + w + k*u + c) % 7, (z + u - k*v + b) % 7)


# Each wire carries one symbol. The same relabeling is seen in a
# different cyclic frame at each port. Action zero undoes itself.
_PORTS = (
    ((3, 5, 4, 0, 2, 1), (1, 0, 5, 3, 6, 2, 4), (2, 5, 1, 2, 1, 5)),
    ((2, 4, 1, 0, 5, 3), (3, 6, 4, 0, 5, 1, 2), (4, 1, 5, 3, 0, 2)),
    ((4, 0, 5, 2, 1, 3), (2, 3, 5, 6, 1, 4, 0), (1, 0, 6, 4, 5, 3)),
    ((1, 3, 0, 5, 2, 4), (6, 2, 0, 1, 3, 5, 4), (5, 3, 2, 0, 4, 6)),
    ((5, 2, 3, 1, 0, 4), (4, 2, 6, 0, 5, 1, 3), (0, 4, 3, 6, 2, 1)),
)


def _ports(s, a):
    p, f, phase = _PORTS[a]
    return tuple((f[(s[j] + r) % 7] - r) % 7 for j, r in zip(p, phase))


# Three interleaved two-digit drums. The reading of the drive drum
# determines a signed displacement on the other drum, including carries.
_DRIVE = ((0, 1, 1, 3), (1, 2, 2, 5), (2, 0, -1, 6),
          (2, 1, 3, 2), (1, 0, -2, 4))


def _drums(s, a):
    i, j, k, b = _DRIVE[a]
    lo, hi = s[i], s[i+3]
    # High and low digits interact, with an extra tooth at the seam.
    delta = k * (lo*hi + 2*lo + 7*hi + (lo + hi >= 7)) + b
    carry, digit = divmod(s[j] + delta, 7)
    t = list(s)
    t[j], t[j+3] = digit, (s[j+3] + carry) % 7
    return tuple(t)


_STEPS = (_mix, _ports, _drums)


def step(world, state, a):
    """Apply action a (0..4) in world (0..2) to a legal six-tuple."""
    if not (0 <= world < 3 and 0 <= a < 5):
        raise ValueError("world or action out of range")
    return _STEPS[world](state, a)
