"""Independent application for the finite-stream language experiment."""
from random import Random


def case():
    source = """stream orders(press: 1..4, minutes: 2..6, tier: 1..3)
let rate = 5 * b.tier * (b.tier + 1) // 2
let penalty = 4 * gap(a.tier, b.tier) if a.tier < b.tier else 0
let delay = a.minutes * (rate + penalty)
let credit = delay if a.press == b.press else 0
total = sum credit for a,b in orders where a before b"""

    def fee(a: int, b: int) -> int:
        if a % 4 != b % 4:
            return 0
        earlier_tier, earlier_length = divmod(a // 4, 5)
        waiting_tier = b // 20
        tariffs = (5, 15, 30)
        uplift = max(0, waiting_tier - earlier_tier) * 4
        return (earlier_length + 2) * (tariffs[waiting_tier] + uplift)

    def events(seed: int, n: int, mode: int) -> list[int]:
        if n < 0 or mode not in (0, 1, 2):
            raise ValueError('expected nonnegative length and a mode in 0..2')
        rng = Random(f'press-admission/{seed}/{mode}')
        if mode == 0:
            return [rng.randrange(60) for _ in range(n)]
        if mode == 1:
            # A popular stock can only run on one press.
            busy = rng.randrange(4)
            values = []
            for _ in range(n):
                press = busy if rng.randrange(5) else rng.randrange(4)
                length = rng.choice((0, 0, 1, 2, 4))
                tier = rng.choice((0, 0, 0, 1, 2))
                values.append(press + 4 * length + 20 * tier)
            return values
        # Agencies send groups of long standard jobs, followed by corrections
        # that need the same stock and receive a higher service tier.
        values = []
        while len(values) < n:
            press = rng.randrange(4)
            size = rng.randrange(6, 38)
            rush = rng.randrange(1, 1 + size // 3)
            for j in range(min(size, n - len(values))):
                if j < size - rush:
                    length, tier = rng.randrange(2, 5), rng.randrange(2)
                else:
                    length, tier = rng.randrange(2), 2
                values.append(press + 4 * length + 20 * tier)
        return values

    note = (
        "At shift opening a print shop releases a backlog onto four independent "
        "presses. Each press handles its assigned orders in booking order with "
        "no gaps. Each waiting minute earns the waiting customer 5, 15 or 30 "
        "cents of credit for service tiers 1, 2 or 3. If the running order has "
        "a lower tier, add 4 cents per tier of difference for each such minute. "
        "A job never waits for its own printing or work on another press. "
        "Sum all customer credits in cents modulo 2^32. The booking code is "
        "(press - 1) + 4 * (minutes - 2) + 20 * (tier - 1)."
    )
    return source, fee, events, note
