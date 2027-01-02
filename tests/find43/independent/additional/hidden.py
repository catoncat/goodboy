"""Independent, closed-form answer tables for twelve bounded first queries."""

from itertools import product
from math import isqrt


def _ceil(n, d):
    return -(-n // d)


def _weekday(day):
    # Day zero is Wednesday. The weekend moves to the following Monday.
    return day + (0, 0, 0, 2, 1, 0, 0)[day % 7]


def _clearing(hour):
    # The last daily clearing is at 15:00. Late submissions roll to 09:00.
    day, h = divmod(hour, 24)
    return 24 * day + (9 if h <= 9 else 12 if h <= 12 else 15 if h <= 15 else 33)


def _coincidence(start, weekday, cohort):
    # 8 and 21 are the projections onto the weekly and four-day cycles.
    return start + (8 * weekday + 21 * cohort - start) % 28


def _roll_length(count, width, height):
    return min(height * _ceil(count, 24 // width),
               width * _ceil(count, 24 // height))


def tasks() -> list[tuple[str, tuple[int, ...], str, list[int]]]:
    result = []

    def add(family, dims, names, var, bound, predicate, answer):
        params = ", ".join(f"{name}: u32" for name in names)
        extents = ", ".join(f"{d}u" for d in dims)
        source = (
            f"discover fn target({params}) -> u32 over ({extents}) {{\n"
            f"    first {var} in {bound}u {{ {predicate} }}\n"
            "}\n"
        )
        table = [answer(*point) for point in product(*map(range, dims))]
        result.append((family, dims, source, table))

    # Settlement dates are expressed as absolute days or hours from an epoch.
    family = "settlement_calendar"
    add(family, (46, 7, 2), ("filed", "hold", "late"), "day", 55,
        "day >= filed + hold + late && (day + 2u) % 7u < 5u",
        lambda f, h, l: _weekday(f + h + l))

    # Two payroll cutoffs per fortnight, with a configurable lead time.
    add(family, (93, 8), ("filed", "notice"), "day", 108,
        "day >= filed + notice && (day % 14u == 3u || day % 14u == 11u)",
        lambda f, n: f + n + min((3 - f - n) % 14, (11 - f - n) % 14))

    add(family, (5, 24, 6), ("day", "hour", "review"), "slot", 130,
        "slot >= day * 24u + hour + review && slot % 24u >= 9u "
        "&& slot % 24u <= 15u && slot % 3u == 0u",
        lambda d, h, r: _clearing(24 * d + h + r))

    # A bank's weekly settlement day must coincide with the merchant batch.
    add(family, (31, 7, 4), ("ready", "weekday", "cohort"), "day", 58,
        "day >= ready && day % 7u == weekday && day % 4u == cohort",
        _coincidence)

    family = "print_production"
    # Smallest square label panel with an unprinted margin on all four sides.
    add(family, (241, 4), ("labels", "margin"), "side", 23,
        "side >= 2u * margin && (side - 2u * margin) * (side - 2u * margin) >= labels",
        lambda n, m: 2 * m + (isqrt(n - 1) + 1 if n else 0))

    # Four folded sheets per signature, four pages per sheet, two per insert.
    add(family, (203, 5), ("pages", "inserts"), "sheets", 57,
        "sheets * 4u >= pages + inserts * 2u && sheets % 4u == 0u",
        lambda p, i: 4 * _ceil(p + 2 * i, 16))

    # All prints in the run share one orientation on a 24-inch roll.
    add(family, (61, 4, 4), ("copies", "extra_width", "extra_height"), "length", 121,
        "length / (3u + extra_height) * (24u / (5u + extra_width)) >= copies "
        "|| length / (5u + extra_width) * (24u / (3u + extra_height)) >= copies",
        lambda c, w, h: _roll_length(c, w + 5, h + 3))

    # After setup, the first impression in every block of eleven is sampled.
    add(family, (137, 7), ("copies", "setup"), "sheets", 157,
        "sheets >= setup && sheets - setup - (sheets - setup + 10u) / 11u >= copies",
        lambda n, s: s + n + _ceil(n, 10))

    family = "cloud_capacity"
    # Five addresses in each allocated subnet are reserved by the platform.
    add(family, (513,), ("hosts",), "bits", 11,
        "(1u << bits) >= hosts + 5u",
        lambda h: (h + 4).bit_length())

    # At least one worker must stay online even when the queue is empty.
    add(family, (47, 5, 4), ("jobs", "spares", "extra_slots"), "nodes", 28,
        "nodes > spares && (jobs + (nodes - spares) - 1u) / (nodes - spares) "
        "<= 2u + extra_slots",
        lambda j, s, e: s + max(1, _ceil(j, 2 + e)))

    # Provision full storage groups with two parity disks in each group.
    add(family, (59, 4, 4), ("data", "reserve", "extra_drives"), "disks", 125,
        "disks % (4u + extra_drives) == 0u "
        "&& disks - 2u * (disks / (4u + extra_drives)) >= data + reserve",
        lambda d, r, e: (4 + e) * _ceil(d + r, 2 + e))

    # A transfer gets nine units per minute during its burst, then three.
    add(family, (121, 8), ("volume", "burst"), "minutes", 41,
        "(minutes <= burst && minutes * 9u >= volume) "
        "|| (minutes > burst && burst * 9u + (minutes - burst) * 3u >= volume)",
        lambda v, b: max(_ceil(v, 9), _ceil(v - 6 * b, 3)))

    return result
