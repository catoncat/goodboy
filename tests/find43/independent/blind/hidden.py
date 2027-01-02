"""Sealed application cases. Reference functions operate on mathematical integers."""
from __future__ import annotations

from itertools import product
from textwrap import dedent


def tasks() -> list[tuple[str, tuple[int, ...], str, list[int]]]:
    cases = []

    def add(signature, reference, body):
        axes = [field.split(":") for field in signature.split()]
        dims = tuple(int(extent) for _, extent in axes)
        params = ", ".join(name + ": u32" for name, _ in axes)
        box = ", ".join(str(d) + "u" for d in dims)
        lines = dedent(body).strip().splitlines()
        source = (f"discover fn target({params}) -> u32 over ({box}) {{\n"
                  + "".join("    " + line + "\n" for line in lines) + "}\n")
        table = [reference(*point) & 0xffffffff for point in product(*map(range, dims))]
        cases.append((family, dims, source, table))

    family = "tariff"

    # Metered water, with successive marginal rates.
    add("volume:146",
        lambda v: 2*v + 3*max(0, v-24) + 4*max(0, v-80), """
        if volume <= 24u { return volume * 2u; }
        let middle = volume - 24u;
        if middle <= 56u { return 48u + middle * 5u; }
        return 48u + 56u * 5u + (middle - 56u) * 9u;
    """)

    # Rental includes the first stretch of road per day.
    add("days:9 miles:113",
        lambda d, m: 31*d + 2*max(m-9*d, 0), """
        let rent = days * 31u;
        let allowance = days * 9u;
        if miles <= allowance { return rent; }
        return rent + (miles - allowance) * 2u;
    """)

    # Parking has a grace period and a day ceiling.
    add("ticks:101",
        lambda t: min(75, 3*max(0, t-6)), """
        if ticks < 7u { return 0u; }
        let charge = (ticks - 6u) * 3u;
        if charge > 75u { return 75u; }
        return charge;
    """)

    # A merchandise threshold waives distance-dependent freight.
    add("items:38 zone:11",
        lambda n, z: n*8 + (5+2*z)*int(0 < n < 15), """
        let subtotal = items * 8u;
        if subtotal == 0u { return 0u; }
        if subtotal >= 120u { return subtotal; }
        return subtotal + 5u + zone * 2u;
    """)

    # Group admission, children count toward eligibility.
    add("adults:23 juniors:17",
        lambda a, j: 12*a + 7*j - 2*(a+j)*int(a+j >= 18), """
        let party = adults + juniors;
        if party < 18u { return adults * 12u + juniors * 7u; }
        return adults * 10u + juniors * 5u;
    """)

    # A sale commission with a floor and a high-value accelerator.
    add("sales:184",
        lambda s: max(40, 3*s + 2*max(s-100, 0)), """
        let normal = sales * 3u;
        if normal < 40u { return 40u; }
        if sales > 100u { return 300u + (sales - 100u) * 5u; }
        return normal;
    """)

    # A repair plan covers labor but never parts, up to the plan balance.
    add("hours:15 parts:13 credit:6",
        lambda h, p, c: p*4 + h*9 - min(h*9, c*12), """
        let labor = hours * 9u;
        let invoice = parts * 4u + labor;
        let cover = credit * 12u;
        if labor < cover { return invoice - labor; }
        return invoice - cover;
    """)

    # Percentage payment fee with rounding and a per-transfer minimum.
    add("amount:281",
        lambda a: max(int(a != 0)*3, -(-a*7//100)), """
        if amount == 0u { return 0u; }
        let fee = (amount * 7u + 99u) / 100u;
        if fee < 3u { return 3u; }
        return fee;
    """)

    # Crew overtime determined by combined weekday and weekend hours.
    add("regular:47 holiday:21",
        lambda r, h: 6*min(40, r+h) + 9*max(0, r+h-40) + 4*h, """
        let hours = regular + holiday;
        let wages = regular * 6u + holiday * 10u;
        if hours <= 40u { return wages; }
        return wages + (hours - 40u) * 3u;
    """)

    # Matching grant doubles the first portion and limits the match per donor.
    add("gift:81 donors:10",
        lambda g, d: g + min(g, 5*d) + min(g, 2*d), """
        let boost = donors * 2u;
        if gift <= boost { return gift * 3u; }
        let ceiling = donors * 5u;
        if gift <= ceiling { return gift * 2u + boost; }
        return gift + ceiling + boost;
    """)

    # Courier charges on the larger of scale and dimensional weight.
    add("mass:25 bulk:33",
        lambda m, b: 4*max(m, -(-b//2)) + 11*int(max(m, -(-b//2)) > 0), """
        let rated = (bulk + 1u) / 2u;
        if rated > mass { return 11u + rated * 4u; }
        if mass == 0u { return 0u; }
        return 11u + mass * 4u;
    """)

    # Family passes admit two dependents per sponsor at no extra cost.
    add("sponsors:11 children:18 guests:5",
        lambda s, c, g: 15*s + 7*(c-min(c, 2*s)) + 11*g, """
        let tickets = sponsors * 15u + guests * 11u;
        if children > sponsors * 2u {
            let extra = children - sponsors * 2u;
            return tickets + extra * 7u;
        }
        return tickets;
    """)

    family = "packing"

    # Cases hold twelve bottles. A partial case needs a separator.
    add("bottles:169",
        lambda n: 3*(-(-n//12)) + int(n % 12 != 0), """
        let cases = bottles / 12u;
        if bottles % 12u == 0u { return cases * 3u; }
        return cases * 3u + 4u;
    """)

    # Empty positions in the last sheet of address labels.
    add("orders:42 returns:19",
        lambda a, b: (-(2*a+b)) % 15, """
        let labels = orders * 2u + returns;
        let used = labels % 15u;
        if used == 0u { return 0u; }
        return 15u - used;
    """)

    # Number of new complete assemblies after combining existing stock.
    add("frames:28 wheels:37",
        lambda f, w: min(f, w//3), """
        let triples = wheels / 3u;
        if frames * 3u <= wheels { return frames; }
        return triples;
    """)

    # Signatures of sixteen pages, each printed copy needs a cover.
    add("pages:95 copies:12",
        lambda p, c: c*((p+15)//16 + int(p>0)), """
        if pages == 0u { return 0u; }
        let extra = (pages - 1u) / 16u;
        return copies * (extra + 2u);
    """)

    # Use a van for a small party left over after filling coaches.
    add("riders:291",
        lambda n: 9*((n+35)//36) - 5*int(1 <= n % 36 <= 8), """
        let full = riders / 36u;
        let tail = riders % 36u;
        if tail == 0u { return full * 9u; }
        if tail <= 8u { return full * 9u + 4u; }
        return (full + 1u) * 9u;
    """)

    # All cartons can be rotated together on a rectangular pallet.
    add("width:32 depth:34",
        lambda w, d: max((w//3)*(d//5), (w//5)*(d//3)), """
        let along = (width / 3u) * (depth / 5u);
        let across = (width / 5u) * (depth / 3u);
        if across > along { return across; }
        return along;
    """)

    # Cut lengths with a saw kerf only between consecutive pieces.
    add("stock:93 bars:9",
        lambda s, b: b*sum(8*n-1 <= s for n in range(1, s+1)), """
        let runs = stock / 8u;
        if stock % 8u == 7u { return (runs + 1u) * bars; }
        return runs * bars;
    """)

    # Rolls of stamps sold in tens once loose inventory has been used.
    add("letters:53 loose:21",
        lambda n, s: max(0, -((s-n)//10)), """
        if loose >= letters { return 0u; }
        let missing = letters - loose;
        return 1u + (missing - 1u) / 10u;
    """)

    # Consolidate pairs of small parcels before adding large parcels to cages.
    add("small:23 large:17 reserved:3",
        lambda s, l, r: -(-(s+2*(l+r))//12), """
        let slots = large + reserved + small / 2u;
        if small % 2u == 1u { return (slots + 6u) / 6u; }
        return (slots + 5u) / 6u;
    """)

    # Factory ships only complete eight-packs. Count all unshipped units.
    add("made:62 crates:15",
        lambda n, c: n - 8*min(n//8, c), """
        let capacity = crates * 8u;
        if made > capacity { return made - capacity; }
        return made % 8u;
    """)

    # A tray accepts four standard cups or two jumbo cups in separate rows.
    add("standard:27 jumbo:18",
        lambda s, j: (s+3)//4 + (j+1)//2, """
        let rows = (standard + 3u) / 4u + jumbo / 2u;
        if jumbo % 2u == 0u { return rows; }
        return rows + 1u;
    """)

    # Trade in coupon strips, receiving one bonus ticket per five strips.
    add("singles:33 strips:22",
        lambda a, b: (a+6*b)//6 + (a+6*b)//30, """
        let whole = strips + singles / 6u;
        if whole < 5u { return whole; }
        return whole + whole / 5u;
    """)

    family = "calendar"

    # Days until a scheduled weekday, including today.
    add("day:84 weekday:7",
        lambda d, w: (w-d) % 7, """
        let today = day % 7u;
        if today <= weekday { return weekday - today; }
        return 7u - (today - weekday);
    """)

    # Completion hour on a twelve-hour clock with no zero.
    add("start:24 duration:39",
        lambda h, n: 1+(h+n-1)%12, """
        let dial = (start + duration) % 12u;
        if dial == 0u { return 12u; }
        return dial;
    """)

    # Productive days in an interval starting on Monday.
    add("elapsed:367",
        lambda n: sum(i % 7 < 5 for i in range(n)), """
        let weekdays = elapsed / 7u * 5u;
        let tail = elapsed % 7u;
        if tail > 5u { return weekdays + 5u; }
        return weekdays + tail;
    """)

    # Shuttle position on an out-and-back route.
    add("minute:98 origin:9",
        lambda m, o: 11-abs((m+o)%22-11), """
        let stop = (minute + origin) % 22u;
        if stop <= 11u { return stop; }
        return 22u - stop;
    """)

    # Handover rolls to the next business morning after cutoff or weekends.
    def dispatch(d, h):
        first = int(h >= 16)
        return next(k for k in range(first, 4) if (d+k) % 7 < 5)

    add("day:35 hour:24", dispatch, """
        let dow = day % 7u;
        if dow >= 5u { return 7u - dow; }
        if hour < 16u { return 0u; }
        if dow == 4u { return 3u; }
        return 1u;
    """)

    # Four crews rotate every three days, with a relief crew for night duty.
    add("day:63 offset:4 night:2",
        lambda d, o, n: (d//3+o+2*n)%4, """
        let crew = (day / 3u + offset) % 4u;
        if night == 0u { return crew; }
        return (crew + 2u) % 4u;
    """)

    # First train strictly after arrival, on a staggered timetable.
    add("arrival:125 platform:6",
        lambda a, p: a + 1 + (3*p-a-1)%20, """
        let phase = platform * 3u;
        let slot = arrival / 20u * 20u + phase;
        if slot > arrival { return slot; }
        return slot + 20u;
    """)

    # Elapsed hours of a shift ending at the next occurrence of clock-out.
    add("clockin:24 clockout:24",
        lambda a, b: 1+(b-a-1)%24, """
        let nextday = clockout + 24u;
        if clockout > clockin { return clockout - clockin; }
        return nextday - clockin;
    """)

    # Quarterly credits are replaced by a larger year-end dividend.
    add("months:73 rate:13",
        lambda m, r: sum(r*(4 if i%12 == 0 else 1) for i in range(3, m+1, 3)), """
        let years = months / 12u;
        let annual = years * 7u * rate;
        let part = months % 12u;
        if part < 3u { return annual; }
        return annual + part / 3u * rate;
    """)

    # A pump is already partway through its on/off cycle when metering starts.
    add("minutes:65 phase:13",
        lambda m, p: sum((t+p)%13 < 8 for t in range(m)), """
        let stop = minutes + phase;
        let cycles = stop / 13u;
        let tail = stop % 13u;
        if phase >= 8u {
            if tail >= 8u { return cycles * 8u; }
            return cycles * 8u + tail - 8u;
        }
        if tail >= 8u { return cycles * 8u + 8u - phase; }
        return cycles * 8u + tail - phase;
    """)

    # Remaining minutes of a night service window on a five-minute clock.
    add("hour:24 tick:12",
        lambda h, t: 5*max(0, 108-((h-21)*12+t)%288), """
        let stamp = hour * 60u + tick * 5u;
        if hour < 6u { return 360u - stamp; }
        if hour >= 21u { return 1800u - stamp; }
        return 0u;
    """)

    # Number of billing boundaries crossed during a subscription extension.
    add("start:17 span:21 phase:3",
        lambda a, n, p: sum((a+i+p)%9 == 0 for i in range(1, n+1)), """
        let position = (start + phase) % 9u;
        let left = 9u - position;
        if span < left { return 0u; }
        return 1u + (span - left) / 9u;
    """)

    family = "layout"

    # Delivery distance from a depot on a perpendicular street network.
    add("street:31 avenue:29",
        lambda x, y: abs(x-12) + abs(y-9), """
        if street < 12u {
            let west = 12u - street;
            if avenue < 9u { return west + (9u - avenue); }
            return west + (avenue - 9u);
        }
        let east = street - 12u;
        if avenue < 9u { return east + (9u - avenue); }
        return east + (avenue - 9u);
    """)

    # Linear location of a bin on a serpentine picking path.
    add("row:29 column:23",
        lambda r, c: 23*r + 11 + (-1)**r*(c-11), """
        let first = row * 23u;
        if row % 2u == 0u { return first + column; }
        return first + 22u - column;
    """)

    # Number of shelf positions inside both a display and a movable shade.
    add("start:25 span:17 offset:2",
        lambda a, n, o: len(set(range(a, a+n)) & set(range(6+o, 19+o))), """
        let edge = 6u + offset;
        let endcap = edge + 13u;
        let stop = start + span;
        if stop <= edge || start >= endcap { return 0u; }
        if start < edge {
            if stop > endcap { return 13u; }
            return stop - edge;
        }
        if stop > endcap { return endcap - start; }
        return span;
    """)

    # Largest square poster after trimming a border on all four sides.
    add("width:19 height:17 trim:3",
        lambda w, h, b: max(0, min(w,h)-2*b)**2, """
        let border = trim * 2u;
        if width <= border || height <= border { return 0u; }
        if width < height {
            let side = width - border;
            return side * side;
        }
        let side = height - border;
        return side * side;
    """)

    # Ring index in a 31 by 31 garden.
    add("east:31 north:31",
        lambda x, y: max(abs(x-15), abs(y-15)), """
        let high = east + north;
        if east >= north {
            if high >= 30u { return east - 15u; }
            return 15u - north;
        }
        if high >= 30u { return north - 15u; }
        return 15u - east;
    """)

    # Paired seats counted from the nearest aisle, with a central divider.
    add("seat:26 section:13",
        lambda s, r: r*13 + min(s, 25-s), """
        let base = section * 13u;
        if seat < 13u { return base + seat; }
        return base + (25u - seat);
    """)

    # Paint needed for a one-cell perimeter, including narrow frames.
    add("columns:37 rows:31",
        lambda x, y: x*y - max(0,x-2)*max(0,y-2), """
        let area = columns * rows;
        if columns < 3u || rows < 3u { return area; }
        return columns * 2u + (rows - 2u) * 2u;
    """)

    # Shortest conveyor route between stations on a circular belt.
    add("pickup:32 dropoff:32",
        lambda a, b: min((a-b)%32, (b-a)%32), """
        let ahead = (dropoff + 32u - pickup) % 32u;
        if ahead <= 16u { return ahead; }
        return 32u - ahead;
    """)

    # Rows in a triangular auditorium, with capacity capped by the hall.
    add("rows:82",
        lambda r: sum(min(i, 24) for i in range(1, r+1)), """
        let square = rows * (rows + 1u);
        if rows <= 24u { return square / 2u; }
        return 300u + (rows - 24u) * 24u;
    """)

    # Squared cable distance to the nearer end of a horizontal service rail.
    add("xpos:25 ypos:23",
        lambda x, y: min((x-4)**2, (x-20)**2) + y*y, """
        let vertical = ypos * ypos;
        if xpos < 4u {
            let gap = 4u - xpos;
            return vertical + gap * gap;
        }
        if xpos <= 12u {
            let gap = xpos - 4u;
            return vertical + gap * gap;
        }
        if xpos < 20u {
            let gap = 20u - xpos;
            return vertical + gap * gap;
        }
        let gap = xpos - 20u;
        return vertical + gap * gap;
    """)

    # Visible width after panning a fixed-width viewport along a ribbon.
    add("length:41 pan:27",
        lambda n, p: len(range(p, min(p+12, n))), """
        if pan >= length { return 0u; }
        let available = length - pan;
        if available > 12u { return 12u; }
        return available;
    """)

    # Rail supports at both ends and every fifth unit, shared at corners.
    def supports(w, h):
        def along(n):
            return set(range(0, n, 5)) | {n}
        return len({(x,y) for x in along(w) for y in (0,h)}
                   | {(x,y) for x in (0,w) for y in along(h)})

    add("width:33 height:33", supports, """
        let across = (width + 4u) / 5u;
        let up = (height + 4u) / 5u;
        if width == 0u || height == 0u { return across + up + 1u; }
        return 2u * (across + up);
    """)

    return cases
