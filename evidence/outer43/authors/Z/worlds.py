"""Two small, deterministic intervention benchmarks. Indices are zero-based."""

__all__ = ("step", "world")


def step(world, state, a):
    """Apply button a (0..4) to six base-seven digits in world 0..2."""
    if world == 0:
        total = a + 1
        out = []
        for j in range(6):
            total = (total + state[(j + a + 1) % 6]) % 7
            out.append(total)
        return tuple(out)

    if world == 1:
        x, y = state[a], state[a + 1]
        pair = ((y + 1) % 7, (x + y * y + 1) % 7)
        return state[:a] + pair + state[a + 2:]

    if world == 2:
        dst, src, sign = ((0, 1, 1), (1, 2, 1), (2, 0, 1),
                          (0, 2, -1), (1, 0, -1))[a]
        x = state[dst] + 7 * state[dst + 3]
        y = state[src] + 7 * state[src + 3]
        z = (x + sign * y + (1 << a)) % 49
        out = list(state)
        out[dst], out[dst + 3] = z % 7, z // 7
        return tuple(out)

    raise ValueError("world must be 0, 1 or 2")


def world(i):
    """Return a fresh button-major table of integer readings."""
    if i == 0:
        return [[5 * b + s % 5 if b < 5 else 5 * (s // 5) + b - 5
                 for s in range(25)] for b in range(10)]

    if i == 1:
        maps = ((1, 1), (1, 5), (1, 11), (1, 17),
                (-1, 0), (-1, 7), (-1, 19), (2, 3))
        return [[(m * s + t) % 31 for s in range(31)] for m, t in maps]

    if i == 2:
        rays = [(1, k) for k in range(7)] + [(0, 1)]
        table = []
        for b, (u, v) in enumerate(rays):
            row = []
            for j, (x, y) in enumerate(rays):
                factor = 1 if j == b else x * v - y * u
                for r in range(1, 7):
                    row.append(6 * b + (r * factor) % 7 - 1)
            table.append(row)
        return table

    raise ValueError("i must be 0, 1 or 2")
