"""An ordered symbol stream with additive observations at each prefix."""
from random import Random


def make():
    # Every occurrence contributes, even when its start falls inside another
    # occurrence or several different signatures finish on the same tick.
    marks = (('010', 2), ('101', 3), ('01010', 5), ('10101', 7),
             ('01210', 9), ('0101010', 11), ('0220', 4))
    patterns = [(bytes(map(int, word)), points) for word, points in marks]

    def query(word):
        line = bytes(word)
        points = 0
        for signature, weight in patterns:
            start = line.find(signature)
            while start >= 0:
                points += weight
                start = line.find(signature, start + 1)
        return points

    # This verifier retains an ordinary six-tick history. It shares neither
    # transition code nor lookup data with the reference or the baseline.
    def step(state, symbol):
        window = state + (symbol,)
        delta = 0
        if symbol == 0:
            if window[-3:-1] == (0, 1):
                delta = 2
                if window[-5:-3] == (0, 1):
                    delta += 5
                    if window[-7:-5] == (0, 1):
                        delta += 11
            elif window[-5:-1] == (0, 1, 2, 1):
                delta = 9
            elif window[-4:-1] == (0, 2, 2):
                delta = 4
        elif symbol == 1 and window[-3:-1] == (1, 0):
            delta = 3
            if window[-5:-3] == (1, 0):
                delta += 7
        return window[-6:], delta

    # Shift-And, one bit per position. At a pattern boundary the first bit
    # is always offered, so the preceding terminal bit cannot affect a match.
    masks = [0, 0, 0]
    first = position = 0
    terms = []
    for signature, weight in patterns:
        first |= 1 << position
        for symbol in signature:
            masks[symbol] |= 1 << position
            position += 1
        terms.append(f'(((active >> {position - 1}u) & 1u) * {weight}u)')
    if position > 32:
        raise ValueError('patterns no longer fit a u32')
    goodboy = f"""fn main() {{
    let mask = new u32[3u];
    mask[0u] = {masks[0]}u;
    mask[1u] = {masks[1]}u;
    mask[2u] = {masks[2]}u;
    while true {{
        let line = read_line();
        if eof() {{ break; }}
        var active = 0u;
        var score = 0u;
        each i in len(line) {{
            active = ((active << 1u) | {first}u) & mask[line[i] - 48u];
            score = score + {' + '.join(terms)};
        }}
        print(show(score));
    }}
}}
"""

    def sample(seed, n, mode):
        if n < 0 or mode not in (0, 1, 2):
            raise ValueError('expected nonnegative length and mode 0, 1 or 2')
        rng = Random(seed)
        if mode == 0:
            return [rng.randrange(3) for _ in range(n)]
        out = []
        if mode == 1:
            # Long stable readings separated by occasional ambiguous edges.
            while len(out) < n:
                out.extend([0] * rng.randint(4, 31))
                if rng.randrange(3) == 0:
                    out.extend([2] * rng.randint(1, 3))
                out.extend([1] * rng.randint(3, 18))
        else:
            # A vibrating detector oscillates before it settles.
            while len(out) < n:
                phase = rng.randrange(2)
                out.extend((phase + i) % 2 for i in range(rng.randint(6, 43)))
                out.extend(rng.choice(((0, 2, 2, 0), (0, 1, 2, 1, 0), (1, 1, 1))))
        return out[:n]

    note = (
        "A parcel belt detector reports clear (0), occupied (1) or unreadable "
        "(2) at each tick. Its diagnostic counter starts at zero per line. "
        "Credit 2 for each 010, 3 for 101, 5 for 01010, 7 for 10101, 9 for "
        "01210, 11 for 0101010 and 4 for 0220. Count overlapping occurrences "
        "and every signature ending on a tick. The score of a prefix includes "
        "all occurrences wholly inside it. The Goodboy baseline uses Shift-And "
        "with a single 32-bit active-position set and three constant masks. "
        "Each symbol takes one mask lookup, a shift, OR and AND, then seven "
        "weighted terminal-bit reads. It prints the final score modulo 2^32."
    )
    return 3, query, (), step, goodboy, sample, note
