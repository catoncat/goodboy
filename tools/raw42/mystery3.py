"""An independent ordered-event workload."""
from random import Random


def task(seed: int):
    rng = Random(f"arena-contracts/{seed}")
    check = rng.randrange(4, 13)
    shared = rng.randrange(19, 42)
    nearby = rng.randrange(5, 15)
    falloff = rng.randrange(1, 3)
    excess = rng.randrange(7, 35)
    source = f"""fn charge(a: u32, b: u32) -> u32 {{
    let first = a >> 3u;
    let next = b >> 3u;
    let booked = (a & 7u) + 1u;
    let added = (b & 7u) + 1u;
    var steps = (next + 8u - first) & 7u;
    if steps > 4u {{
        steps = 8u - steps;
    }}
    var cents = {check}u;
    if steps == 0u {{
        cents = cents + booked * {shared}u;
    }}
    if steps == 1u {{
        cents = cents + booked * {nearby}u;
    }}
    if steps <= 2u {{
        let limit = booked + steps * {falloff}u;
        if added > limit {{
            let over = added - limit;
            cents = cents + {excess}u * (3u - steps) * over * over;
        }}
    }}
    return cents;
}}
"""

    def charge(a: int, b: int) -> int:
        prior_sector, prior_level = divmod(a, 8)
        new_sector, new_level = divmod(b, 8)
        delta = abs(new_sector - prior_sector)
        distance = min(delta, 8 - delta)
        overlap = (shared, nearby, 0, 0, 0)[distance] * (prior_level + 1)
        glare = max(0, new_level - prior_level - falloff * distance)
        return check + overlap + excess * max(0, 3 - distance) * glare**2

    note = (
        "An arena sells illuminated signs around eight equally spaced sectors "
        "of a ring. A booking code is 8 times the sector plus the brightness "
        "tier minus one. The first booking in each ordered pair has a visibility "
        "guarantee. Every later booking pays for review and any loss of exposure "
        f"to that earlier sponsor. Review costs {check} cents. The credit per "
        f"earlier brightness tier is {shared} cents in the same sector, {nearby} "
        "in neighboring sectors, and zero elsewhere. At shortest ring distance "
        f"d <= 2, brightness above the earlier tier plus {falloff} times d incurs "
        f"another {excess} times (3 - d) cents per squared tier of excess. "
        "Total all charges for i < j modulo 2^32, including repeat bookings."
    )
    return source, charge, note


def events(seed: int, n: int, mode: int) -> list[int]:
    if n < 0 or mode not in (0, 1, 2):
        raise ValueError("expected a nonnegative length and mode 0, 1 or 2")
    rng = Random(f"arena-placements/{seed}/{mode}")
    if mode == 0:
        return [rng.randrange(64) for _ in range(n)]
    codes = []
    if mode == 1:
        # Sector-by-sector sales sessions with a shared package per sponsor.
        sector = rng.randrange(8)
        while len(codes) < n:
            level = rng.randrange(8)
            group = min(n - len(codes), rng.randrange(9, 86))
            for _ in range(group):
                tier = level if rng.randrange(5) else rng.randrange(8)
                codes.append(8 * sector + tier)
            sector = (sector + rng.choice((1, 1, 1, -1, 2))) % 8
    else:
        # Premium inventory is concentrated near the entrance across the seam
        # between sectors seven and zero. Later sales favor brighter signs.
        for i in range(n):
            sector = rng.choice((6, 7, 7, 7, 0, 0, 0, 1)) if rng.randrange(8) else rng.randrange(8)
            level = min(7, (6 * i) // n + rng.randrange(3))
            codes.append(8 * sector + level)
    return codes
