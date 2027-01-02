"""Deterministic public table format only. Does not import the system under test."""
from random import Random


def table(n, rule):
    return tuple(rule(i) for i in range(n))


def compose(buttons, steps):
    v = tuple(range(len(buttons[0])))
    for key in steps:
        v = tuple(buttons[key][i] for i in v)
    return v


def encode(rng, buttons, wanted):
    # The control panel and internal sensor codes have unrelated wirings.
    n = len(wanted)
    codes = list(range(n))
    rng.shuffle(codes)
    codes.append(n)
    rng.shuffle(buttons)

    def rename(v):
        out = [None] * n
        for x, y in enumerate(v):
            out[codes[x]] = codes[y]
        return tuple(out)

    return [rename(b) for b in buttons], rename(wanted)


def trays(seed):
    # A tray feeder can cut the deck, invert the first few slots, or
    # distribute one slot at a time to alternating magazines.
    rng = Random(seed)
    n = rng.choice((7, 8, 9))
    cut = rng.randrange(1, n)
    k = rng.randrange(3, n)
    buttons = [table(n, lambda i: (i - cut) % n),
               table(n, lambda i: k-1-i if i < k else i),
               table(n, lambda i: i//2 + (i%2)*((n+1)//2))]
    if rng.randrange(2):
        buttons.append(table(n, lambda i: n-1-i))
    old_order = [rng.randrange(len(buttons)) for _ in range(rng.randrange(7, 12))]
    wanted = compose(buttons, old_order)
    assert sorted(wanted) == list(range(n))
    return encode(rng, buttons, wanted)


def meter(seed):
    # Reproduce a retired meter's calibration curve at the certified input
    # levels. Clips, integer truncations and snapping are all irreversible.
    rng = Random(seed)
    n = rng.randrange(20, 36)
    up, down, step = rng.randint(1, 5), rng.randint(1, 4), rng.choice((2, 3, 4))
    buttons = [table(n, lambda i: min(n-1, i + up)),
               table(n, lambda i: max(0, i - down)),
               table(n, lambda i: i - i%step),
               table(n, lambda i: min(n-1, (3*i+1)//2)),
               table(n, lambda i: (3*i+2)//4)]
    if rng.randrange(2):
        buttons.append(table(n, lambda i: min(n-1, i + (i%step != 0))))
    stages = [rng.randrange(len(buttons)) for _ in range(rng.randrange(6, 10))]
    curve = compose(buttons, stages)
    wanted = [v if i in (0, n-1) or rng.randrange(5) else n for i, v in enumerate(curve)]
    return encode(rng, buttons, wanted)


def dock(seed):
    # A lost warehouse cart accepts a compass direction each tick, with
    # bumpers at walls. A single broadcast must park it from ANY legal cell.
    rng = Random(seed)
    width = rng.randint(4, 6)
    height = rng.randint(4, 5)
    floor = [(x, y) for x in range(width) for y in range(height) if rng.randrange(8) >= 2]
    n = len(floor)
    index = {p: i for i, p in enumerate(floor)}
    buttons = [tuple(index.get((x+dx, y+dy), i) for i, (x, y) in enumerate(floor))
               for dx, dy in ((1,0),(-1,0),(0,1),(0,-1))]
    wanted = [rng.randrange(n)] * n
    return encode(rng, buttons, wanted)


def emit(buttons, wanted):
    n = len(wanted)
    assert 2 <= n <= 64 and 2 <= len(buttons) <= 12
    assert all(len(b) == n and all(0 <= x < n for x in b) for b in buttons)
    assert all(0 <= x <= n for x in wanted)
    print(n, len(buttons), *(x for b in buttons for x in b), *wanted)


if __name__ == "__main__":
    for family, seeds in [
        (trays, (300, 301, 303, 306, 309, 310, 337, 317, 318, 320, 336, 345)),
        (meter, (301, 302, 304, 309, 311, 313, 315, 317, 319, 325, 333, 336)),
        (dock, (308, 309, 316, 335, 338, 354, 355, 358, 363, 374, 375, 380)),
    ]:
        for seed in seeds:
            emit(*family(seed))
