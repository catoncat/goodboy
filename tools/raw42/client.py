"""Frozen Goodboy clients, with independent Python reference implementations."""
from random import Random

U32 = (1 << 32) - 1

PICKUPS = """
// Group pickup bookings into departure manifests. Preserve reservation order
// within a departure, and charge one dispatch for each distinct manifest.
job pickups(seed: u32, n: u32, horizon: u32) -> u32 {
    var ticket = seed;
    rank departures, board by row in n {
        ticket = ticket * 22695477u + 1u;
        let minute = ((ticket >> 16u) * horizon) >> 16u;
        let route = (ticket >> 10u) & 63u;
        yield (minute << 6u) | route;
    }
    var last = 4294967295u;
    var runs = 0u;
    var audit = 2166136261u;
    each p in n {
        let id = board[p];
        let trip = departures[id];
        if trip != last {
            runs = runs + 1u;
            last = trip;
        }
        audit = (audit ^ id) * 16777619u;
        audit = (audit ^ trip) * 16777619u;
    }
    return audit ^ (runs * 73u + n);
}
"""

STOCK = """
// Replay absolute inventory counts. A location and a local product number
// identify a bin. The most recently posted count supersedes older records.
job stock(seed: u32, n: u32, catalog: u32) -> u32 {
    var state = seed;
    rank bins, newest reverse by line in n {
        state = state * 747796405u + 2891336453u;
        let site = state >> 27u;
        let item = (state >> 8u) & catalog;
        yield (site << 24u) | item;
    }
    var last = 4294967295u;
    var onhand = 0u;
    var audit = 2166136261u;
    each p in n {
        let line = newest[p];
        let bin = bins[line];
        if bin != last {
            onhand = onhand + ((line * 2654435761u + seed) >> 24u);
            last = bin;
        }
        audit = (audit ^ line) * 16777619u;
        audit = (audit ^ bin) * 16777619u;
    }
    return audit ^ onhand;
}
"""


def _audit(keys, indices):
    # Every original (index, key) pair appears once, in the required order.
    h = 2166136261
    for i in indices:
        h = ((h ^ i) * 16777619) & U32
        h = ((h ^ keys[i]) * 16777619) & U32
    return h


def _pickups(seed, count, horizon):
    keys = []
    for _ in range(count):
        seed = (22695477 * seed + 1) & U32
        minute = (seed // 65536) * horizon // 65536
        keys.append(64 * minute + (seed // 1024) % 64)
    order = sorted(range(count), key=keys.__getitem__)
    return _audit(keys, order) ^ (len(set(keys)) * 73 + count)


def _stock(seed, count, catalog):
    state = seed
    keys, latest = [], {}
    for row in range(count):
        state = (747796405 * state + 2891336453) & U32
        key = (state // (1 << 27)) * (1 << 24) + ((state // 256) % (catalog + 1))
        keys.append(key)
        latest[key] = row
    onhand = sum(((row * 2654435761 + seed) & U32) >> 24 for row in latest.values())
    order = sorted(reversed(range(count)), key=keys.__getitem__)
    return _audit(keys, order) ^ onhand


def generate(seed: int) -> list[tuple[str, str, bytes, bytes, int]]:
    """Return (client name, Goodboy source, stdin, expected stdout, requests)."""
    rng = Random(seed)
    clients = []
    for name, source, oracle in [('pickups', PICKUPS, _pickups), ('stock', STOCK, _stock)]:
        lines, answers = [], []
        for _ in range(14):
            state = rng.getrandbits(32)
            if name == 'pickups':
                count = rng.randrange(32001, 72810)
                parameter = rng.randrange(2131, 3928)
            else:
                count = rng.randrange(22647, 79140)
                parameter = (1 << rng.randrange(10, 17)) - 1
            lines.append(f'{name} {state} {count} {parameter}\n')
            answers.append(f'{oracle(state, count, parameter):08x}\n')
        clients.append((name, source, ''.join(lines).encode('ascii'),
                        ''.join(answers).encode('ascii'), len(lines)))
    return clients
