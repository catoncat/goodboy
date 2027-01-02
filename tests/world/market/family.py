"""Independent endowments and dawn asset changes for Delta Union."""

from random import Random


# Each map gives field sites, oven sites and four relative oven offsets.
# The fourth layout has a farm bakery at local position zero.
_MAPS = (
    # Tenant plots
    ((0, 3, 6, 10, 14, 17, 20, 23, 27, 31, 34, 36),
     (0, 4, 11, 18, 25, 32, 37), (1, 10, 19, 0)),
    # Wage farms
    ((0, 3, 9, 16, 24, 30, 36),
     (0, 4, 7, 11, 14, 18, 21, 25, 29, 34, 37), (4, 7, 11, 0)),
    # Farm kitchens
    ((0, 3, 8, 12, 15, 20, 24, 27, 32, 36),
     (0, 4, 8, 11, 15, 19, 24, 28, 32, 37), (20, 4, 8, 0)),
    # Market town
    ((0, 3, 7, 13, 16, 21, 28, 32, 36),
     (0, 4, 10, 15, 22, 27, 30, 37), (4, 16, 9, 0)),
)


def _stock(kind, field, oven, rng):
    """Allocate cash, grain and bread by local economic conditions."""
    if kind == 0:
        # Cash-poor growers can share harvests. Buyers have working capital.
        coin = rng.randint(3, 5) if oven else rng.randrange(2) if field else rng.randint(1, 4)
        grain = rng.randrange(3) if field else int(oven and rng.randrange(2))
        loaf = rng.randint(1, 2) if oven else int(rng.randrange(6) == 0)
    elif kind == 1:
        # Large employers hold payroll. Many small bakeries start with little grain.
        coin = rng.randint(5, 7) if field else rng.randint(2, 4) if oven else rng.randrange(4)
        grain = rng.randint(1, 2) if field else int(oven and rng.randrange(3) == 0)
        loaf = oven
    elif kind == 2:
        # Small farm kitchens have inputs and relatively little money.
        coin = rng.randint(1, 3) if oven else rng.randrange(3)
        grain = rng.randint(1, 2) if oven else field
        loaf = oven
    else:
        # Some households have savings, others have food to sell.
        coin = rng.randint(2, 5) if oven else rng.choice((0, 0, 1, 2, 4, 6, 7))
        grain = rng.choice((0, 0, 1, 2))
        loaf = rng.randint(1, 2) if oven else rng.choice((0, 0, 1, 1, 2))
    return [coin, field, oven, grain, loaf]


def make(seed):
    """Return fresh resident rows and sparse dawn replacements for seeds 1..24."""
    if type(seed) is not int or not 1 <= seed <= 24:
        raise ValueError("expected an integer seed in 1..24")

    block, kind = divmod(seed - 1, 4)
    layout = min(block, 3)
    fields, ovens, offsets = _MAPS[kind]
    rng = Random(4 * layout + kind + 1)
    hub = rng.randrange(40)
    direction = rng.choice((-1, 1))
    x = []
    for row in range(40):
        site = (direction * (row - hub)) % 40
        field = int(site in fields)
        oven = int((site - offsets[layout]) % 40 in ovens)
        x.append(_stock(kind, field, oven, rng))

    disruptions = {}
    if block >= 4:
        field, oven = x[hub][1:3]
        closed = (0, oven) if block == 4 else (field, 0)
        disruptions = {37: [(hub, *closed)], 49: [(hub, field, oven)]}
    return x, disruptions
