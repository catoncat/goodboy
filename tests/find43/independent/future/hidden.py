"""Deterministic Goodboy first problems. The answer builders never read Goodboy."""
from bisect import bisect_left
from itertools import accumulate, product
from math import isqrt


def _ceil(n, d):
    return -(-n // d)


def _production(put):
    # Each new tier of a seedling stand extends the previous shelf by one pot.
    def stand(pots, base):
        area = 2 * pots + base * (base + 1)
        n = (isqrt(4 * area + 1) - 1) // 2
        return n - base + int(n * (n + 1) < area)

    put("pots base", (83, 6), "tiers", 14,
        "tiers * (tiers + 2u * base + 1u) >= 2u * pots", stand)

    # Parallel print and cover lines must both finish the order.
    put("books heads phase", (47, 5, 3), "ticks", 31,
        "ticks * (heads + 2u) >= books && (ticks + phase) / 3u * 5u >= books",
        lambda n, h, p: max(_ceil(n, h + 2), 3 * _ceil(n, 5) - p))

    # Merge the two oven dispatch calendars, including simultaneous unloads.
    def firing(tiles, kiln, age):
        events = sorted((period * i - offset, size)
                        for period, offset, size in [(6, kiln, 4), (10, age, 7)]
                        for i in range(1, 1 + _ceil(tiles, size)))
        amounts = list(accumulate((size for _, size in events), initial=0))
        return ([0] + [t for t, _ in events])[bisect_left(amounts, tiles)]

    put("tiles kiln age", (73, 4, 3), "hours", 61,
        "(hours + kiln) / 6u * 4u + (hours + age) / 10u * 7u >= tiles", firing)

    # At the shift change the minimum wage rises and a one-time premium is due.
    def payroll(credit, shift):
        cut = shift + 3
        if credit <= cut * 4:
            return _ceil(credit, 4)
        return cut + max(1, _ceil(credit - cut * 4 - 9, 7))

    put("credit shift", (103, 7), "hours", 21,
        "(hours <= shift + 3u && hours * 4u >= credit) || "
        "(hours > shift + 3u && hours * 7u + 9u >= credit + (shift + 3u) * 3u)",
        payroll)

    # Square exhibition floor. Whole booths cannot cross an aisle.
    def exhibition(booths, extra):
        return min(max(3 * rows, (extra + 2) * _ceil(booths, rows))
                   for rows in range(1, booths + 1)) if booths else 0

    put("booths extra", (121, 6), "side", 57,
        "(side / 3u) * (side / (extra + 2u)) >= booths", exhibition)

    # Shift cycles include cleaning breaks and a separate inspector's quota.
    def packing(lots, rate, staff, reserve):
        work = _ceil(lots, rate + 1)
        made = work + (work - 1) // 4 if work else 0
        audited = _ceil(max(0, lots - reserve), staff + 1)
        return max(made, audited)

    put("lots rate staff reserve", (33, 3, 3, 3), "turns", 40,
        "(turns - turns / 5u) * (rate + 1u) >= lots && "
        "turns * (staff + 1u) + reserve >= lots", packing)


def _meet(*windows, start=0):
    """Combine independently available phases of pairwise coprime periods."""
    residues, cycle = [0], 1
    for period, slots in windows:
        step = pow(cycle, -1, period)
        residues = [x + cycle * (((s - x) * step) % period)
                    for x in residues for s in slots]
        cycle *= period
    return min(start + (x - start) % cycle for x in residues)


def _calendar(put):
    # A direct transfer needs the train and the ferry at the same minute.
    put("train ferry", (11, 13), "minute", 143,
        "minute % 11u == train && minute % 13u == ferry",
        lambda t, f: _meet((11, [t]), (13, [f])))

    # Dock allocation starts only after clearance. The lock stays open two days.
    put("clearance tide berth", (12, 7, 9), "day", 75,
        "day >= clearance && (day + tide) % 7u < 2u && day % 9u == berth",
        lambda c, t, b: _meet((7, [-t, 1 - t]), (9, [b]), start=c))

    # Two permitted instrument runs per cycle, except on maintenance days.
    put("run service", (17, 11), "day", 34,
        "(day % 17u == run || day % 17u == (run + 6u) % 17u) && "
        "(day + service) % 11u >= 3u",
        lambda r, s: _meet((17, [r, r + 6]), (11, range(3 - s, 11 - s))))

    # The buyer can ship via either a regional or an express sorting centre.
    def pickup(ready, hub, van):
        local = _meet((8, [hub]), (5, [van]), start=ready)
        express = _meet((7, [1, 2]), (6, [van]), start=ready)
        return min(local, express)

    put("ready hub van", (21, 8, 5), "slot", 61,
        "slot >= ready && ((slot % 8u == hub && slot % 5u == van) || "
        "((slot + 6u) % 7u < 2u && slot % 6u == van))", pickup)

    # A scheduled wash can begin in either of two adjacent staffed hours.
    put("pump crew meter delay", (5, 7, 4, 6), "hour", 146,
        "hour >= delay && hour % 5u == pump && (hour + 7u - crew) % 7u <= 1u "
        "&& hour % 4u == meter",
        lambda p, c, m, d: _meet((5, [p]), (7, [c, c + 1]), (4, [m]), start=d))

    # Batch release at an assigned minute within each matching workday.
    def release(arrival, team):
        day, part = divmod(arrival, 12)
        minute = (team * 5 + 2) % 12
        day += int(part > minute)
        return 12 * (day + (team - day) % 7) + minute

    put("arrival team", (107, 7), "stamp", 191,
        "stamp >= arrival && (stamp / 12u) % 7u == team && "
        "stamp % 12u == (team * 5u + 2u) % 12u", release)


def _allocation(put):
    # Fill exactly with small and large reels, with limited small stock.
    def reels(extra, stock):
        length = extra + 60
        limit = min(10 + stock, length // 7)
        small = limit - (limit - pow(7, -1, 11) * length) % 11
        return (length - 7 * small) // 11

    put("extra stock", (73, 6), "large", 13,
        "11u * large <= 60u + extra && (60u + extra - 11u * large) % 7u == 0u "
        "&& 11u * large + 7u * (10u + stock) >= 60u + extra", reels)

    # Consolidate standard and chilled deliveries in mixed vehicles.
    # Each dedicated vehicle carries six dry or four cold crates.
    def mixed(dry, cold, fleet):
        return min(max(0, _ceil(dry - 6 * d, 4), _ceil(cold - 4 * (fleet - d), 3))
                   for d in range(fleet + 1))

    put("dry cold fleet", (17, 13, 4), "vans", 6,
        "(dry <= 4u * vans || (dry + 5u - 4u * vans) / 6u <= fleet) && "
        "((dry <= 4u * vans && cold <= 3u * vans + fleet * 4u) || "
        "(dry > 4u * vans && cold + 4u * ((dry + 5u - 4u * vans) / 6u) "
        "<= 3u * vans + 4u * fleet))", mixed)

    # Recover a damaged roll by trimming from the front. The rest must tile
    # into whole panels, with a minimum gap between panels and no end gap.
    def trim(damage, surplus, gauge):
        pitch = gauge + 6
        panels = (78 + surplus - damage + 2) // pitch
        return 78 + surplus - (panels * pitch - 2)

    put("damage surplus gauge", (11, 13, 6), "cut", 22,
        "cut >= damage && (80u + surplus - cut) % (gauge + 6u) == 0u", trim)

    # Open the fewest additional studio rooms. Each room type holds a whole
    # number of unbroken teams. Two old rooms remain reserved for training.
    def studio(teams, size, rooms):
        places = max(0, rooms - 2) * (19 // (size + 2))
        return _ceil(max(0, teams - places), 31 // (size + 2))

    put("teams size rooms", (25, 7, 5), "opened", 9,
        "opened * (31u / (size + 2u)) >= teams || "
        "(rooms > 2u && opened * (31u / (size + 2u)) + "
        "(rooms - 2u) * (19u / (size + 2u)) >= teams)", studio)

    # Divert a minimum quantity to retail so the rest fits either of two
    # wholesale case standards. Contract limits apply separately.
    def retail(order, pallet, rack):
        total = order + 30
        return total - max(min(total // 8, pallet + 2) * 8,
                           min(total // 13, rack + 1) * 13)

    put("order pallet rack", (41, 5, 4), "loose", 71,
        "loose <= order + 30u && (((order + 30u - loose) % 8u == 0u && "
        "order + 30u <= loose + 8u * (pallet + 2u)) || "
        "((order + 30u - loose) % 13u == 0u && order + 30u <= loose + 13u * (rack + 1u)))",
        retail)

    # Pack an exact rectangle on a landscape pallet. Find the shortest
    # permissible long edge by taking the largest divisor below the diagonal.
    def pallet(order):
        count = order + 1
        short = max(d for d in range(1, isqrt(count) + 1) if count % d == 0)
        return count // short

    put("order", (211,), "columns", 212,
        "columns != 0u && (order + 1u) % columns == 0u && "
        "(order + 1u) / columns <= columns", pallet)


def _routing(put):
    # Address along a serpentine warehouse picking route.
    put("aisle bay", (15, 16), "stop", 240,
        "stop / 16u == aisle && ((aisle % 2u == 0u && stop % 16u == bay) || "
        "(aisle % 2u == 1u && stop % 16u + bay == 15u))",
        lambda a, b: 16 * a + (15 - b if a % 2 else b))

    # A quadtree scanner visits the four subimages in row-major order.
    def scan(col, row):
        address = 0
        for i in reversed(range(4)):
            address = address * 4 + ((row >> i) & 1) * 2 + ((col >> i) & 1)
        return address

    put("col row", (16, 16), "pixel", 256,
        "(pixel & 85u) == (col & 1u) + (col & 2u) * 2u + (col & 4u) * 4u + (col & 8u) * 8u "
        "&& (pixel & 170u) == (row & 1u) * 2u + (row & 2u) * 4u + "
        "(row & 4u) * 8u + (row & 8u) * 16u", scan)

    # Staggered trays on a carousel. Offset advances once per revolution.
    def carousel(tray, pocket, pitch):
        turn = (tray - pitch) % 13
        return 11 * turn + (pocket - turn * pitch) % 11

    put("tray pocket pitch", (13, 11, 6), "step", 143,
        "(step / 11u + pitch) % 13u == tray && "
        "(step % 11u + (step / 11u) * pitch) % 11u == pocket", carousel)

    # Imposition: a press feeds 4-by-4 tiles, alternating their orientation.
    def press(x, y, face):
        tile = 4 * (y // 4) + x // 4
        within = 4 * (y % 4) + x % 4
        return 16 * tile + (15 - within if (tile + face) % 2 else within)

    put("x y face", (16, 16, 2), "feed", 256,
        "feed / 64u == y / 4u && (feed / 16u) % 4u == x / 4u && "
        "(((feed / 16u + face) % 2u == 0u && feed % 16u == (y % 4u) * 4u + x % 4u) || "
        "((feed / 16u + face) % 2u == 1u && feed % 16u + (y % 4u) * 4u + x % 4u == 15u))",
        press)

    # A cart can collect a bin from any stop inside a circular reach zone.
    # The earliest reachable row determines the leftmost stop on that row.
    def cart(x, y, reach):
        row = max(0, y - reach)
        span = isqrt(reach ** 2 - (y - row) ** 2)
        return 15 * row + max(0, x - span)

    put("x y reach", (15, 12, 5), "point", 180,
        "(point % 15u) * (point % 15u) + x * x + (point / 15u) * (point / 15u) + y * y "
        "<= reach * reach + 2u * ((point % 15u) * x + (point / 15u) * y)", cart)

    # Two depot zones may serve a customer. Each has a rotating queue of
    # loading doors. Recover the first dispatch number across both zones.
    def depot(zone, door, backup, shift):
        def ticket(z):
            return z * 13 + (door - z * z - shift * z) % 13
        return min(ticket(zone), ticket((zone + backup + 1) % 11))

    put("zone door backup shift", (11, 13, 3, 2), "ticket", 143,
        "(ticket / 13u == zone || ticket / 13u == (zone + backup + 1u) % 11u) && "
        "(ticket + (ticket / 13u) * (ticket / 13u + shift)) % 13u == door", depot)


def tasks() -> list[tuple[str, tuple[int, ...], str, list[int]]]:
    result = []

    def put(names, dims, var, bound, predicate, answer):
        args = ", ".join(f"{name}: u32" for name in names.split())
        extents = ", ".join(f"{d}u" for d in dims)
        src = (f"discover fn target({args}) -> u32 over ({extents}) {{\n"
               f"    first {var} in {bound}u {{ {predicate} }}\n"
               "}\n")
        table = [answer(*point) for point in product(*map(range, dims))]
        result.append((family, dims, src, table))

    for family, build in (("production", _production),
                          ("calendar", _calendar),
                          ("allocation", _allocation),
                          ("routing", _routing)):
        build(put)
    return result
