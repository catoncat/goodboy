"""Strandlines. Drifting floats pass open water and stop at the first fixture.

Each bank of switches raises a float or stretches a net. Raising both builds
a breakwater. Water reports a passing float, nets report a catch, and solid
obstacles stay dark. The two tide tables disagree only on how nets land fish.
"""

from random import Random


# Coast length, switch count, tide, run length. Every run is shorter than
# half a circuit, so opposite arrivals must come from separate floats.
_COASTS = (
    (12, 2, "ebb", 2),
    (33, 5, "swell", 4),
    (21, 4, "return", 2),
    (29, 7, "ebb", 4),
    (8, 3, "swell", 2),
    (45, 6, "return", 3),
    (48, 8, "ebb", 7),
    (17, 4, "swell", 3),
    (27, 2, "return", 4),
    (25, 3, "ebb", 6),
    (40, 6, "swell", 6),
    (18, 8, "return", 5),
)
WATER, FLOAT, NET, WALL = range(4)


def _coast(seed):
    n, d, tide, run = _COASTS[(seed - 1) % len(_COASTS)]
    # The negative control shares its coastline with the last positive case.
    rng = Random(seed or len(_COASTS))
    flow = rng.choice((-1, 1))
    # Neighboring villages share wiring within a stretch of coast.
    offset = rng.randrange(n)
    width = rng.randint(3, 6)
    banks = []
    for _ in range(0, n, width):
        pins = rng.sample(range(d), rng.choice((d // 2, (d + 1) // 2)))
        banks.append(sum(1 << pin for pin in pins))
    masks = tuple(banks[((i + offset) % n) // width] for i in range(n))
    return n, d, tide, run, flow, masks


def make(seed):
    """Return dimensions, a stateless pair of tide tables and a direct witness."""
    n, d, tide, run, flow, masks = _coast(seed)
    full = (1 << d) - 1
    currents = (flow, -flow) if tide == "swell" else (flow,)

    def probe(x):
        if not isinstance(x, str) or len(x) != n * d or x.strip("01"):
            raise ValueError("expected one binary switch word per site")
        roles = []
        for i, bank in enumerate(masks):
            word = int(x[i*d:(i+1)*d], 2)
            roles.append(bool(word & bank) + 2 * bool(word & (full ^ bank)))

        # Launch a wave in each current. Store the arrival distances at nets.
        seen = ["0"] * n
        hits = {}
        for start, role in enumerate(roles):
            if role != FLOAT:
                continue
            for step in currents:
                for distance in range(1, run + 1):
                    j = (start + step * distance) % n
                    if roles[j] == WATER:
                        seen[j] = "1"
                        continue
                    if roles[j] == NET:
                        hits.setdefault(j, []).append(distance)
                        seen[j] = "1"
                    break

        left = "".join(seen)
        if seed == 0:
            return left, left
        for j, arrivals in hits.items():
            if tide == "ebb":
                # One table closes the net on the final tick.
                lost = arrivals[0] == run
            elif tide == "swell":
                # Simultaneous pulls from opposite sides release the catch.
                lost = len(arrivals) == 2 and arrivals[0] == arrivals[1]
            else:
                # A wall at the far edge of clear water sends a wave back.
                lost = roles[(j + flow * run) % n] == WALL and all(
                    roles[(j + flow * k) % n] == WATER for k in range(1, run)
                )
            if lost:
                seen[j] = "0"
        return left, "".join(seen)

    if seed == 0:
        return n, d, probe, None

    # Lay out just the fixtures needed for a single disputed catch.
    net = (7 * seed + 3) % n
    words = [0] * n

    def place(index, role):
        i = index % n
        bank = masks[i] if role == FLOAT else full ^ masks[i]
        words[i] = bank & -bank if role != WALL else full

    place(net, NET)
    if tide == "ebb":
        place(net - flow * run, FLOAT)
    elif tide == "swell":
        gap = 1 + (seed // 3) % run
        place(net - gap, FLOAT)
        place(net + gap, FLOAT)
    else:
        place(net - flow, FLOAT)
        place(net + flow * run, WALL)
    witness = "".join(format(word, f"0{d}b") for word in words)
    return n, d, probe, witness


def _reference(coast, x, identical):
    """Read each receiver's two sight lines independently of wave propagation."""
    n, d, tide, run, flow, masks = coast
    glyph = {frozenset(): ".", frozenset([True]): "F",
             frozenset([False]): "N", frozenset([True, False]): "#"}
    sites = []
    for i, bank in enumerate(masks):
        pins = x[i*d:(i+1)*d][::-1]
        active = {bool(bank & (1 << k)) for k, bit in enumerate(pins) if bit == "1"}
        sites.append(glyph[frozenset(active)])
    line = "".join(sites[flow * i] for i in range(n)) * 3
    left, right = ["0"] * n, ["0"] * n
    for i in range(n, 2 * n):
        if line[i] not in ".N":
            continue
        before = line[i-run:i][::-1]
        after = line[i+1:i+run+1]
        a = before.lstrip(".")
        b = after.lstrip(".")
        upstream = a.startswith("F")
        downstream = tide == "swell" and b.startswith("F")
        if not (upstream or downstream):
            continue
        j = flow * i % n
        left[j] = "1"
        rejected = (
            (tide == "ebb" and before == "." * (run - 1) + "F")
            or (tide == "swell" and upstream and downstream and len(a) == len(b))
            or (tide == "return" and after == "." * (run - 1) + "#")
        )
        if identical or line[i] == "." or not rejected:
            right[j] = "1"
    return "".join(left), "".join(right)


def _check():
    dimensions = set()
    controls = 0
    for seed in range(13):
        n, d, probe, witness = make(seed)
        coast = _coast(seed)
        assert 8 <= n <= 48 and 2 <= d <= 8 and 2 * coast[3] < n
        if seed:
            assert (n, d) not in dimensions
            dimensions.add((n, d))
        assert (witness is None) == (seed == 0)
        empty = "0" * (n * d)

        def check(x, differences):
            assert len(x) == n * d and set(x) <= {"0", "1"}
            pair = probe(x)
            assert pair == _reference(coast, x, seed == 0), (seed, x)
            assert all(len(y) == n and set(y) <= {"0", "1"} for y in pair)
            assert sum(a != b for a, b in zip(*pair)) == differences, (seed, x)
            return pair

        check(empty, 0)
        check("1" * (n * d), 0)
        controls += 2
        for site in range(n):
            for value in range(1, 1 << d):
                word = format(value, f"0{d}b")
                check(empty[:site*d] + word + empty[(site+1)*d:], 0)
                controls += 1
        # The identical coast also sees a genuine multi-site catch.
        case = witness if seed else make(12)[3]
        first = check(case, int(seed != 0))
        if not seed:
            positive = make(12)[2](case)
            assert positive[0] != positive[1] and first == (positive[0],) * 2
        check(empty, 0)
        n2, d2, again, w2 = make(seed)
        assert (n2, d2, w2) == (n, d, witness)
        assert probe(case) == again(case) == first
    print(f"PASS: 13 coasts, {controls} controls, 12 witnesses, identical seed 0")


if __name__ == "__main__":
    _check()
