"""Bell rounds. Two listeners use different editions of a ringing score.

Each tower has two banks of switches. Odd parity on either bank rings
one of three pitches, and even parity on both banks leaves a rest.
Starting at any ringing tower, follow the next ringing towers in order
for at most one circuit. The score describes pitch changes modulo three
and spacing in tower positions. Each matching nonempty prefix toggles
the lamp at its last tower. One edition drops the final change.
"""

# Tower count, switch count, pitch changes, meter, example spacings.
# A dot allows any spacing, t requires one tick and r requires a rest.
# Comparisons refer to the preceding spacing, e.g. > means slowing down.
_SCORES = (
    ( 8, 2, "102",     ".r.",     "121"),
    (11, 3, "120",     "t..",     "112"),
    (15, 5, "2011",    "..=.",    "1221"),
    (18, 2, "1120",    ".>..",    "1321"),
    (22, 6, "21012",   ".t..t",   "11211"),
    (19, 4, "1012",    "r.<.",    "2211"),
    (28, 7, "20210",   "..=..",   "21121"),
    (31, 3, "110201",  "...t..",  "112121"),
    (26, 8, "21201",   ".>.<.",   "12211"),
    (36, 5, "100212",  "t..r..",  "112211"),
    (39, 4, "2210120", "..=..t.", "1221112"),
    (43, 6, "121100",  ".r..>.",  "121121"),
    (48, 7, "2010211", "..<.=..", "1212211"),
)


def _score(seed):
    if not 0 <= seed <= 0xffffffff:
        raise ValueError("expected an unsigned 32-bit seed")
    row = _SCORES[1 + (seed - 1) % 12 if seed else 0]
    n, d, melody, meter, example = row
    key = (1664525 * seed + 1013904223) & 0xffffffff
    bank = 1 + ((key >> 4) % ((1 << d) - 2))
    direction = -1 if key & 1 else 1
    return n, d, bank, direction, tuple(map(int, melody)), meter, example


def _opening(seed):
    n, d, bank, direction, changes, _, example = _score(seed)
    other = ((1 << d) - 1) ^ bank
    a, b = bank & -bank, other & -other
    towers = [0] * n
    site, pitch = (7 * seed + 3) % n, seed % 3
    tones = (a, b, a | b)
    towers[site] = tones[pitch]
    for step, change in zip(example, changes, strict=True):
        site = (site + direction * int(step)) % n
        pitch = (pitch + change) % 3
        towers[site] = tones[pitch]
    return ''.join(format(v, f'0{d}b') for v in towers)


def make(seed):
    n, d, bank, direction, changes, meter, _ = _score(seed)
    other = ((1 << d) - 1) ^ bank
    order = tuple((direction * i) % n for i in range(n))
    blank = '0' * n

    def probe(x):
        if len(x) != n * d or x.strip('01'):
            raise ValueError("expected a site-major bitmap")
        notes = []
        for time, site in enumerate(order):
            start = site * d
            v = int(x[start:start+d], 2)
            tone = ((v & bank).bit_count() & 1) + 2 * ((v & other).bit_count() & 1)
            if tone:
                notes.append((time, tone))
        size = len(notes)
        if size < 2:
            return blank, blank

        short = bytearray(b'0' * n)
        extra = []
        for start, (time, tone) in enumerate(notes):
            previous = 0
            for j in range(min(size - 1, len(changes))):
                later, new = notes[(start + j + 1) % size]
                gap = (later - time) % n
                if (new - tone) % 3 != changes[j]:
                    break
                rule = meter[j]
                if ((rule == 't' and gap != 1) or (rule == 'r' and gap == 1)
                        or (rule == '=' and gap != previous)
                        or (rule == '<' and gap >= previous)
                        or (rule == '>' and gap <= previous)):
                    break
                if j + 1 == len(changes):
                    extra.append(order[later])
                else:
                    short[order[later]] ^= 1
                previous, time, tone = gap, later, new
        left = short.decode('ascii')
        if not seed or not extra:
            return left, left
        for site in extra:
            short[site] ^= 1
        return left, short.decode('ascii')

    return n, d, probe, _opening(seed) if seed else None


def _reference(seed, x):
    """Read switch columns individually and reconstruct prefixes backwards."""
    n, d, mask, direction, changes, meter, _ = _score(seed)
    pitches = {}
    for i in range(n):
        tone = 0
        for col in range(d):
            if x[i*d + col] == '1':
                tone ^= 1 if mask & (1 << (d - col - 1)) else 2
        if tone:
            pitches[i] = tone - 1

    def matches(path):
        gaps = [dist for _, dist in path[1:]]
        for j, delta in enumerate(gaps):
            if (path[j][0] + changes[j]) % 3 != path[j+1][0]:
                return False
            last = gaps[j-1] if j else 0
            if not {'.': True, 't': delta == 1, 'r': delta > 1,
                    '=': last == delta, '>': last < delta, '<': last > delta}[meter[j]]:
                return False
        return True

    lamps = [[0] * n, [0] * n]
    for end in pitches:
        path = [(pitches[end], 0)]
        distance = 0
        for offset in range(1, n):
            site = (end - direction * offset) % n
            if site in pitches:
                path[0] = (path[0][0], offset - distance)
                path.insert(0, (pitches[site], 0))
                distance = offset
                if matches(path):
                    if len(path) <= len(changes):
                        lamps[0][end] ^= 1
                        lamps[1][end] ^= 1
                    elif seed:
                        lamps[1][end] ^= 1
                if len(path) > len(changes):
                    break
    return tuple(''.join(map(str, line)) for line in lamps)


def _check():
    dimensions = set()
    for seed in range(13):
        n, d, probe, witness = make(seed)
        assert 8 <= n <= 48 and 2 <= d <= 8
        assert (n, d) not in dimensions
        dimensions.add((n, d))
        assert (witness is None) == (seed == 0)
        zero = '0' * (n*d)
        quiet = ('0' * n,) * 2
        assert probe(zero) == probe('1' * (n*d)) == quiet
        patterns = [format(v, f'0{d}b') for v in range(1, 1 << d)]
        for i in range(0, n*d, d):
            for bits in patterns:
                assert probe(zero[:i] + bits + zero[i+d:]) == quiet, (seed, i, bits)

        example = witness if seed else _opening(0)
        assert len(example) == n*d and set(example) == {'0', '1'}
        pair = probe(example)
        assert pair == _reference(seed, example)
        assert sum(a != b for a, b in zip(*pair, strict=True)) == int(seed != 0)
        assert '1' in pair[0]
        for i in range(0, n*d, d):
            if '1' in example[i:i+d]:
                fewer = example[:i] + '0' * d + example[i+d:]
                left, right = probe(fewer)
                assert left == right and (left, right) == _reference(seed, fewer)
        for shift in (1, n//2, n-1):
            k = shift*d
            moved = example[k:] + example[:k]
            assert probe(moved) == _reference(seed, moved) == tuple(
                line[shift:] + line[:shift] for line in pair)
        striped = ''.join('1' if (i*i + 3*i + seed) % 11 < 5 else '0'
                          for i in range(n*d))
        assert probe(striped) == _reference(seed, striped)
        print(f'seed {seed:2d} passed ({n*len(patterns)} single-site controls)')


if __name__ == '__main__':
    _check()
