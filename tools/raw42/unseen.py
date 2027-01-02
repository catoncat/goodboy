"""Independent masked-key cases and a separately judged Goodboy application."""
from random import Random

_U32 = (1 << 32) - 1


def cases(seed):
    rng = Random(seed)
    layouts = (
        (0x002311ef, 0x88004000, 0x40000000),
        (0x73844000, 0x00000bf0, 0x00000001),
        (0x0681f840, 0x4000000d, 0x00000010),
        (0x80000316, 0x006cd000, 0x01000000),
    )
    for i, (primary, secondary, flag) in enumerate(layouts):
        n = (10667, 27931, 52141, 91103)[i] + rng.randrange(7100)
        base = rng.getrandbits(32)
        reverse = i % 2
        rows = [base ^ (rng.getrandbits(32) & primary) for _ in range(n)]
        yield f'field{i}', rows.copy(), reverse

        # A single late status change. No other key ever toggles its bit.
        rows[n - 1 - rng.randrange(9)] ^= flag
        yield f'flag{i}', rows, reverse

        # A schema transition disables the old fields and opens different ones.
        transition = rng.randint(5*n//8, 7*n//8)
        records = [base ^ (rng.getrandbits(32) & (primary if j < transition else secondary))
                   for j in range(n)]
        yield f'schema{i}', records, 1 - reverse

        # Compact sensor counters packed into two separated fields. At first
        # only one device is active, then other devices join the stream.
        low = (1, 5, 10, 14)[i]
        high = (21, 25, 28, 24)[i]
        active = rng.randrange(2*n//3, 9*n//10)
        readings = []
        for j in range(n):
            station = 0 if j < active else rng.getrandbits(4)
            sample = (j + rng.randrange(7)) % 509
            readings.append(base ^ (sample << low) ^ (station << high))
        yield f'join{i}', readings, reverse

    yield 'flat', [rng.getrandbits(32)] * 14071, 0
    yield 'ladder', [(i // 33) << 20 for i in range(79841)], 1
    yield 'compact', [0xfffd0000 + rng.randrange(70009) for _ in range(26183)], 1
    yield 'edges', [0x60000000] * 42911 + [0x60000080, 0x60000000], 0


_SOURCE = """// Division results for a multi-club road race. The timing console
// stores division, minutes, seconds and binary fractions as separate bytes.
fn finish(division: u32, seconds: u32, fraction: u32) -> u32 {
    return (division << 24u) | ((seconds / 60u) << 16u) | ((seconds % 60u) << 8u) | fraction;
}

// Bibs rotate through eight clubs. Equal times retain bib order. Report
// the host club's sum of places, with places restarting in each division.
job places(seed: u32, n: u32, precision: u32) -> u32 {
    var r = seed;
    rank clock, order by bib in n {
        r = (r ^ (r >> 15u)) * 1597334677u + 9301u;
        let seconds = 720u + (r >> 9u) % 360u;
        let fraction = (r & ((1u << precision) - 1u)) << (8u - precision);
        yield finish(r >> 28u, seconds, fraction);
    }
    var group = 0u;
    var place = 0u;
    var points = 0u;
    each j in n {
        let bib = order[j];
        let category = clock[bib] >> 24u;
        if category != group { place = 0u; group = category; }
        place = place + 1u;
        if (bib & 7u) == (seed & 7u) { points = points + place; }
    }
    return points;
}
"""


def _places(seed, n, bits):
    # Keep separate leaderboards in elapsed ticks, without packing clock bytes.
    divisions = [[] for _ in range(16)]
    scale = 2**bits
    r = seed
    for bib in range(n):
        r = ((r ^ (r // 32768)) * 1597334677 + 9301) % (1 << 32)
        ticks = (720 + r // 512 % 360) * scale + r % scale
        divisions[r // (1 << 28)].append((ticks, bib))
    return sum(place for division in divisions
               for place, (_, bib) in enumerate(sorted(division), 1)
               if bib % 8 == seed % 8) & _U32


def client(seed):
    rng = Random(seed)
    lines, answers = [], []
    for i in range(24):
        origin = rng.getrandbits(32)
        n = (1, 83, 100000)[i] if i < 3 else rng.randint(7311, 97563)
        precision = 1 + i % 5
        lines.append(f'places {origin} {n} {precision}\n')
        answers.append(f'{_places(origin, n, precision):08x}\n')
    return ('places', _SOURCE, ''.join(lines).encode('ascii'),
            ''.join(answers).encode('ascii'), len(lines))
