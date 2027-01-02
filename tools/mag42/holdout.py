"""Two standalone consumers of rank. Only the input stream depends on the seed."""
from random import Random

_U32 = (1 << 32) - 1
_SWEEP = """// Sector power on a rotating radar display. Smooth successive sweeps at
// each azimuth, then integrate the quarter turn ending at the current beam.
job sweep(x: u32, n: u32) -> u32 {
    let origin = x;
    rank k, p by i in n {
        x = (x + 53u) & 2047u;
        yield x;
    }
    var power = 0u;
    var level = 0u;
    var prev = 0u;
    each j in n {
        let id = p[j];
        let bearing = k[id];
        // Reproducible 12-bit probe readings, indexed by capture time.
        let sample = (origin + (id + 1u) * 2654435789u) >> 20u;
        if j == 0u || prev != bearing { level = sample; }
        else { level = (3u*level + sample + 2u) >> 2u; }
        prev = bearing;
        if j + 1u == n || k[p[j+1u]] != bearing {
            if ((x - bearing) & 2047u) < 512u { power = power + level; }
        }
    }
    return power;
}
"""

# Marker edits, the same track at a different time base, and recording
# multiple revisions while the timeline cursor stays at the same tick.
_TRACKS = {
    'markers': (3857 << 19, (1 << 31) - 1),
    'longtake': (30317 << 15, _U32),
    'paused': (1 << 29, (1 << 29) - 1),
}
_INDEX = """// Encoded length of a seek index into an audio editor's revision log.
// Header: number of edits and resume cursor. Entries in time order keep
// the latest revision first so a reader can resolve any tick immediately.
fn octets(v: u32) -> u32 {
    if v < 128u { return 1u; }
    if v < 16384u { return 2u; }
    if v < 2097152u { return 3u; }
    if v < 268435456u { return 4u; }
    return 5u;
}

fn index_size(k: [u32], p: [u32], cursor: u32) -> u32 {
    let n = len(p);
    var size = octets(n) + octets(cursor);
    var tick = 0u;
    var age = 0u;
    each j in n {
        let id = p[j];
        let skip = k[id] - tick;
        if skip != 0u { age = 0u; }
        let current = n - 1u - id;
        size = size + octets(skip) + octets(current - age);
        tick = k[id];
        age = current;
    }
    return size;
}
""" + ''.join(f"""
job {name}(x: u32, n: u32) -> u32 {{
    rank k, p reverse by i in n {{
        x = (x + {step}u) & {mask}u;
        yield x;
    }}
    return index_size(k, p, x);
}}
""" for name, (step, mask) in _TRACKS.items())


def _power(origin, count):
    # Process each capture in chronological order with a dictionary of beams.
    readings = {}
    for i in range(1, count + 1):
        angle = (origin + i * 53) % 2048
        sample = (origin + i * 2654435789) % (1 << 32) // (1 << 20)
        old = readings.get(angle, sample)
        readings[angle] = (3 * old + sample + 2) // 4
    end = origin + count * 53
    return sum(readings.get((end - offset) % 2048, 0) for offset in range(512))


def _width(value):
    return max(1, (value.bit_length() + 6) // 7)


def _size(name, origin, count):
    step, mask = _TRACKS[name]
    ticks = [(origin + i * step) % (mask + 1) for i in range(1, count + 1)]
    encoded = _width(count) + _width(ticks[-1] if ticks else origin)
    # Build the index from newest to oldest, not by simulating reverse rank.
    groups = {}
    for age, tick in enumerate(reversed(ticks)):
        groups.setdefault(tick, []).append(age)
    last = 0
    for tick, ages in sorted(groups.items()):
        encoded += _width(tick - last) + len(ages) - 1
        encoded += sum(_width(age - before) for before, age in zip([0] + ages, ages))
        last = tick
    return encoded


def generate(seed: int) -> list[tuple[str, str, list[tuple[str, str]]]]:
    """Generate fresh requests and independent answers for two complete programs."""
    rng = Random(seed)
    sweep = []
    for n in (0, 1, 9, 127, 2047, 2048, 2049, 13193, 17411, 20261, 22623, 21229):
        x = rng.getrandbits(32)
        sweep.append((f'sweep {x} {n}', f'{_power(x, n):08x}'))
    index = []
    for name, counts in [('markers', (0, 1, 3, 4095, 4096, 4097, 17317, 25039)),
                         ('longtake', (7, 22381)), ('paused', (5, 22937))]:
        for n in counts:
            x = rng.getrandbits(32)
            index.append((f'{name} {x} {n}', f'{_size(name, x, n):08x}'))
    return [('panorama', _SWEEP, sweep), ('timeline', _INDEX, index)]
