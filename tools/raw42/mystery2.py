"""An independent pairwise workload for chronological event streams."""
from random import Random


def task(seed):
    r = Random(seed)
    radius = r.randint(3, 5)
    knee = r.randint(4, 6)
    rate = r.randint(3, 8)
    note = (
        "A radio network admits links in order. Every earlier transmitter stays "
        "active. Each admission incurs a one-time interference score from each "
        "active link. A code is 8 times the channel plus a signal grade from "
        "0 to 7. Higher grades emit more power and require less receiver gain. "
        f"The channel filter has a {radius}-channel skirt. In the same or "
        f"adjacent channel the overload surcharge starts above amplitude {knee} "
        f"with multiplier {rate}. Sum all admission scores modulo 2^32."
    )
    source = f"""fn charge(a: u32, b: u32) -> u32 {{
    let tx = a / 8u;
    let rx = b / 8u;
    var gap = 0u;
    if tx > rx {{ gap = tx - rx; }}
    else {{ gap = rx - tx; }}
    let amplitude = a % 8u + 1u;
    let gain = 8u - b % 8u;
    var coupling = 1u;
    if gap < {radius}u {{
        let overlap = {radius}u - gap;
        coupling = coupling + overlap * overlap;
    }}
    var score = amplitude * amplitude * gain * coupling;
    if gap < 2u && amplitude > {knee}u {{
        let excess = (amplitude - {knee}u) * gain;
        score = score + {rate}u * (2u - gap) * excess * excess;
    }}
    return score;
}}
"""

    def charge(a: int, b: int) -> int:
        old_channel, old_grade = divmod(a, 8)
        new_channel, new_grade = divmod(b, 8)
        distance = abs(new_channel - old_channel)
        power = (old_grade + 1) ** 2
        sensitivity = 8 - new_grade
        spill = 1 + max(0, radius - distance) ** 2
        overload = max(0, old_grade + 1 - knee) ** 2 * sensitivity ** 2
        return power * sensitivity * spill + rate * max(0, 2 - distance) * overload

    return source, charge, note


def events(seed: int, n: int, mode: int) -> list[int]:
    if n < 0 or mode not in (0, 1, 2):
        raise ValueError((n, mode))
    r = Random(seed)
    if mode == 0:
        return [r.randrange(64) for _ in range(n)]
    if mode == 1:
        # A busy local channel with repeated weak-signal admissions.
        center = r.randint(1, 6)
        rows = []
        while len(rows) < n:
            channel = center + r.choice((-1, 0, 0, 0, 1))
            grade = min(r.randrange(8), r.randrange(8), r.randrange(8))
            rows.extend([8 * channel + grade] * r.randint(2, 13))
        return rows[:n]
    # Commission high-power beacons first, then admit weaker clients in
    # reverse channel order. A few neighboring channels open early.
    start = r.randrange(8)
    rows = []
    for i in range(n):
        phase = 16 * i // n
        offset = min(phase, 15 - phase)
        channel = (start + offset + (r.randrange(7) == 0)) % 8
        grade = r.randrange(5, 8) if phase < 8 else r.randrange(3)
        rows.append(8 * channel + grade)
    return rows
