"""Separate unsigned-key streams and a checked end-to-end application."""
from random import Random

_MASK = (1 << 32) - 1


def cases(seed):
    rng = Random(seed)
    for band, (lo, hi) in enumerate(((9301, 20231), (39001, 64609), (88931, 127117))):
        n = rng.randint(lo, hi)
        rev = band % 2
        # Signed measurement errors stored verbatim in unsigned columns.
        scale = (827, 20617, 361019)[band]
        yield f'error{band}', [rng.randint(-scale, scale) & _MASK for _ in range(n)], rev
        # Low cardinality per byte despite eight independently chosen digits.
        bcd = [(i // 10) * 16 + i % 10 for i in range(100)]
        yield f'decimal{band}', [int.from_bytes(bytes(rng.choices(bcd, k=4)), 'big')
                                 for _ in range(n)], 1-rev
        # The marginal digit frequencies conceal dependence between digits.
        salt = rng.getrandbits(16)
        yield f'echo{band}', [(v << 16) | (v ^ salt)
                              for v in (rng.getrandbits(16) for _ in range(n))], rev
        # Roughly equal weight across scales, with many ties at small values.
        yield f'magnitude{band}', [rng.getrandbits(rng.randint(1, 32)) for _ in range(n)], 1-rev
        # A rolling set of active conversations. Either endpoint can change.
        peers = [rng.getrandbits(16) for _ in range(17)]
        edges = []
        for _ in range(n):
            if rng.randrange(41) == 0:
                peers[rng.randrange(len(peers))] = rng.getrandbits(16)
            edges.append((rng.choice(peers) << 16) | rng.choice(peers))
        yield f'contacts{band}', edges, rev

    yield 'tied', [rng.getrandbits(32)] * 19183, 1
    yield 'decreasing', [_MASK - (i // 9) * 331779 for i in range(90797)], 1
    yield 'narrow', [3811049 + rng.randrange(47219) for _ in range(35141)], 0


_SOURCE = """// A shared render worker processes purchased jobs earliest deadline first.
// Ties retain submission order. Bill one credit per started second of
// delay times the customer's service tier. Durations are in milliseconds.
job credits(seed: u32, n: u32, horizon: u32) -> u32 {
    var state = seed | 1u;
    rank deadline, queue by i in n {
        state = state ^ (state << 13u);
        state = state ^ (state >> 17u);
        state = state ^ (state << 5u);
        yield (1u + state % horizon) * 1000u;
    }
    var elapsed = 0u;
    var due = 0u;
    each j in n {
        let id = queue[j];
        let work = seed + (id + 1u) * 3527197013u;
        elapsed = elapsed + 21u + (work >> 24u);
        if elapsed > deadline[id] {
            let tier = 1u + ((work >> 16u) & 3u);
            due = due + tier * ((elapsed - deadline[id] + 999u) / 1000u);
        }
    }
    return due;
}
"""


def _credits(seed, n, horizon):
    # Independent deadline calendar. Append in submission order and visit
    # whole seconds in chronological order, without sorting the request IDs.
    calendar = [[] for _ in range(horizon)]
    state = seed | 1
    for ticket in range(1, n+1):
        state = (state ^ (state * 8192)) & _MASK
        state ^= state // 131072
        state = (state ^ (state * 32)) & _MASK
        work = (seed + ticket * 3527197013) & _MASK
        calendar[state % horizon].append(work)
    now = total = 0
    for sec, jobs in enumerate(calendar, 1):
        for work in jobs:
            now += 21 + work // (1 << 24)
            late = max(0, -(-now // 1000) - sec)
            total += late * (1 + work // 65536 % 4)
    return total & _MASK


def client(seed):
    """Return the application, a line-oriented input stream and expected output."""
    rng = Random(seed)
    requests, answers = [], []
    for _ in range(24):
        origin = rng.getrandbits(32)
        n = rng.randint(9203, 78913)
        horizon = n * rng.randint(69, 142) // 1000
        requests.append(f'credits {origin} {n} {horizon}\n')
        answers.append(f'{_credits(origin, n, horizon):08x}\n')
    return ('credits', _SOURCE, ''.join(requests).encode('ascii'),
            ''.join(answers).encode('ascii'), len(requests))
