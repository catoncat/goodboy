"""Three fixed transition systems. Inputs follow the contract in README.md."""

__all__ = ("step",)

_KEYS = ((1, 2, 4), (2, 5, 1), (4, 3, 6), (6, 1, 3), (3, 6, 5))
_MULT = (3, 5, 2, 4, 3)
_BIAS = (8, 19, 11, 23, 5)


def step(world, state, a):
    """Apply action a to a length-six state and return a fresh tuple."""
    if world == 0:
        u, v, w, x, y, z = state
        p, q, r = _KEYS[a]
        return (x, y, z,
                (u + x*y + p*z + q) % 7,
                (v + y*z + q*x + r) % 7,
                (w + z*x + r*y + p) % 7)

    cells = list(state)
    if world == 1:
        laps, tail = divmod(cells[a] + 1, 5)
        cells[a] = 0
        for d in range(1, 6):
            i = (a + d) % 6
            cells[i] = (cells[i] + laps + (d <= tail)) % 7
    elif world == 2:
        pair = cells[a] + 7 * cells[a + 1]
        code = (_MULT[a] * pair + _BIAS[a]) % 49
        cells[a], cells[a + 1] = divmod(code, 7)
    else:
        raise ValueError("world must be 0, 1 or 2")
    return tuple(cells)
