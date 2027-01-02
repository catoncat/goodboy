"""A chronological two-event workload with a finite independent reference."""
from random import Random


def task(seed):
    r = Random(seed)
    north, south = r.randint(1, 2), r.randint(5, 6)
    block = r.randint(17, 43)
    upper, lower = r.randint(8, 75), r.randint(8, 75)
    entry = r.randint(21, 93)
    match = r.randint(130, 340)
    note = (
        "Each new chess team visits every team that registered before it for "
        "one round-robin match. A venue is row*8 + column on a zero-based "
        f"8 by 8 grid. Allocate {match} cents per match plus the cheapest "
        f"inbound trip at {block} cents per horizontal or vertical block. "
        "The river between columns 3 and 4 is passable only at "
        f"row {north} for {upper} extra cents or row {south} for {lower}. "
        f"Westbound crossings also pay {entry} cents for entry into town. "
        "Accumulate the league budget modulo 2^32."
    )
    source = f"""fn charge(a: u32, b: u32) -> u32 {{
    let host = a % 8u;
    let visitor = b % 8u;
    var dx = 0u;
    if host < visitor {{ dx = visitor - host; }}
    else {{ dx = host - visitor; }}
    var lo = a / 8u;
    var hi = b / 8u;
    if lo > hi {{
        let swap = lo;
        lo = hi;
        hi = swap;
    }}
    var cost = {match}u + (dx + hi - lo) * {block}u;
    if host / 4u != visitor / 4u {{
        var upper = {upper}u;
        if hi < {north}u {{ upper = upper + ({north}u - hi) * {2*block}u; }}
        if lo > {north}u {{ upper = upper + (lo - {north}u) * {2*block}u; }}
        var lower = {lower}u;
        if hi < {south}u {{ lower = lower + ({south}u - hi) * {2*block}u; }}
        if lo > {south}u {{ lower = lower + (lo - {south}u) * {2*block}u; }}
        if upper < lower {{ cost = cost + upper; }}
        else {{ cost = cost + lower; }}
        if host < 4u {{ cost = cost + {entry}u; }}
    }}
    return cost;
}}
"""

    def charge(a: int, b: int) -> int:
        y, x = divmod(a, 8)
        v, u = divmod(b, 8)
        if (x < 4) == (u < 4):
            travel = block * (abs(y - v) + abs(x - u))
        else:
            travel = min(block * (abs(v - row) + abs(u - x) + abs(row - y)) + toll
                         for row, toll in ((north, upper), (south, lower)))
            if u > x:
                travel += entry
        return match + travel

    return source, charge, note


def events(seed: int, n: int, mode: int) -> list[int]:
    if n < 0 or mode not in (0, 1, 2):
        raise ValueError((n, mode))
    r = Random(seed)
    if mode == 0:
        return [r.randrange(64) for _ in range(n)]
    if mode == 1:
        # Multi-team clubs share venues, alongside independent entrants.
        clubs = r.sample(range(64), 6)
        return r.choices(clubs + list(range(64)), weights=[120, 79, 52, 31, 19, 9] + [1]*64, k=n)
    # Registration windows follow districts. Each district includes two
    # adjacent columns and two adjacent rows.
    districts = r.sample(range(16), 16)
    rows = []
    for i in range(n):
        y, x = divmod(districts[16*i//n], 4)
        rows.append(16*y + 2*x + r.choice((0, 1, 8, 9)))
    return rows
