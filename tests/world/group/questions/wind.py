"""Pneumatic post. Each switchboard sets a port type and a routing code.

A sender's lamp stays on. A repeater's lamp senses direct upstream sends.
A dock lights only for its own address. Empty pipe carries a capsule
one site per tick. Other ports stop it unless a rule permits a handoff.
"""

EMPTY, SEND, DOCK, BOOST = range(4)

# Number of sites, switches, address bits, time to live, disputed rule.
_LINES = (
    (17, 4, 2, 3, "standard"),
    (12, 2, 0, 2, "expiry"),
    (16, 3, 1, 3, "tie"),
    (19, 4, 1, 2, "pressure"),
    (22, 5, 2, 3, "forward"),
    (23, 6, 2, 3, "expiry"),
    (29, 5, 2, 4, "tie"),
    (31, 7, 2, 3, "pressure"),
    (8, 4, 2, 2, "forward"),
    (34, 8, 2, 4, "expiry"),
    (41, 6, 3, 5, "tie"),
    (48, 8, 3, 4, "pressure"),
    (13, 7, 4, 4, "forward"),
)


def _line(seed):
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("expected an unsigned 32-bit seed")
    n, d, bits, limit, rule = _LINES[1 + (seed - 1) % 12 if seed else 0]
    state = seed

    def draw(k):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * k) >> 32

    pins = list(range(d))
    for i in range(d - 1, 0, -1):
        j = draw(i + 1)
        pins[i], pins[j] = pins[j], pins[i]
    # Additional contacts toggle address bits in parallel. Some lines have
    # local address presets so equal switch patterns can route differently.
    weights = [0] * d
    for k, pin in enumerate(pins):
        weights[pin] = 1 << (k if k < 2 else 2 + (k - 2) % bits)
    presets = [draw(1 << bits) if n >= 23 else 0 for _ in range(n)]
    return n, d, limit, rule, 2 * draw(2) - 1, weights, presets, draw(n)


def make(seed):
    """Return dimensions, the stateless paired probe and a validation input."""
    n, d, limit, rule, step, weights, presets, start = _line(seed)

    def probe(x):
        if type(x) is not str or len(x) != n * d or x.strip("01"):
            raise ValueError("expected one site-major bitmap")
        ports = []
        for i in range(n):
            word = presets[i] << 2
            for j, weight in enumerate(weights):
                if x[i*d + j] == "1":
                    word ^= weight
            ports.append(word)

        def upstream(i, delta):
            for ticks in range(1, limit + 1):
                p = (i - ticks * delta) % n
                if ports[p] & 3:
                    return p, ticks
            return i, limit + 1

        left = ["0"] * n
        right = left.copy()
        for i, word in enumerate(ports):
            kind = word & 3
            if kind == EMPTY:
                continue
            if kind == SEND:
                left[i] = right[i] = "1"
                continue
            p, t = upstream(i, step)
            source = ports[p] & 3
            if kind == BOOST:
                if source == SEND:
                    left[i] = right[i] = "1"
                continue
            target = word ^ (DOCK ^ SEND)
            hit = ports[p] == target
            a = b = hit
            if rule == "expiry":
                # Does a packet live through the final tick?
                a = hit and t < limit
            elif rule == "tie":
                # Two-way service. Simultaneous arrivals collide or coalesce.
                q, u = upstream(i, -step)
                other = ports[q] == target
                b = hit or other
                a = b and not (hit and other and t == u)
            elif rule == "pressure" and source == BOOST:
                # One repeater rewrites the address. Does it restore pressure?
                q, u = upstream(p, step)
                b = ports[q] == (target ^ (ports[p] & ~3))
                a = b and t + u <= limit
            elif rule == "forward" and source == DOCK and ports[p] != word:
                # Can one misaddressed dock pass a capsule down the line?
                q, u = upstream(p, step)
                b = t + u <= limit and ports[q] == target
            left[i], right[i] = ("1" if a else "0"), ("1" if b else "0")
        return "".join(left), "".join(right)

    if seed == 0:
        return n, d, probe, None

    # Lay out a certificate directly, without running either machine.
    opening = ["0"] * (n * d)

    def put(offset, kind, address=0):
        site = (start + offset * step) % n
        word = kind | ((address ^ presets[site]) << 2)
        for j, mask in enumerate(weights):
            if word & mask:
                opening[site*d + j] = "1"
                word ^= mask
        assert word == 0

    put(0, SEND)
    if rule == "expiry":
        put(limit, DOCK)
    elif rule == "tie":
        put(1, DOCK)
        put(2, SEND)
    elif rule == "pressure":
        put(limit - 1, BOOST, 1)
        put(limit + 1, DOCK, 1)
    else:
        put(1, DOCK, 1)
        put(2, DOCK)
    return n, d, probe, "".join(opening)


def _forward(seed, opening, revised):
    """Independent reference. Send packets forward and record arrival times."""
    n, d, limit, rule, step, weights, presets, _ = _line(seed)
    ports = []
    for site, base in enumerate(presets):
        switches = opening[site*d:(site+1)*d]
        code = base * 4
        for bit, mask in zip(switches, weights):
            if bit == "1":
                code ^= mask
        ports.append((code % 4, code // 4))

    lamps = ["0"] * n
    arrivals = [[] for _ in range(n)]
    for i, (kind, address) in enumerate(ports):
        if kind != SEND:
            continue
        lamps[i] = "1"
        for direction in (step, -step) if rule == "tie" else (step,):
            remaining = limit
            site, age, label, passed = i, 0, address, False
            while remaining:
                site = (site + direction) % n
                age += 1
                remaining -= 1
                occupant, local = ports[site]
                if occupant == EMPTY:
                    continue
                if occupant == BOOST:
                    if not passed and direction == step:
                        lamps[site] = "1"
                    if rule == "pressure" and not passed:
                        label ^= local
                        if revised:
                            remaining = limit
                        passed = True
                        continue
                if occupant == DOCK:
                    if local == label:
                        if revised or rule != "expiry" or age < limit:
                            arrivals[site].append(age)
                    elif rule == "forward" and revised and not passed:
                        passed = True
                        continue
                break
    for i, times in enumerate(arrivals):
        if times and (revised or times.count(min(times)) == 1):
            lamps[i] = "1"
    return "".join(lamps)


def _check():
    sizes = set()
    singles = 0
    for seed in range(13):
        n, d, probe, witness = make(seed)
        assert 8 <= n <= 48 and 2 <= d <= 8 and (n, d) not in sizes
        sizes.add((n, d))
        zero = "0" * (n*d)
        assert probe(zero) == probe("1" * (n*d)) == (zero[:n], zero[:n])
        weights = _line(seed)[5]
        send_bit = 1 << (d - 1 - weights.index(1))
        dock_bit = 1 << (d - 1 - weights.index(2))
        for i in range(n):
            lamp = zero[:i] + "1" + zero[i+1:n]
            for code in range(1, 1 << d):
                x = zero[:i*d] + format(code, f"0{d}b") + zero[(i+1)*d:]
                left, right = probe(x)
                expected = lamp if code & send_bit and not code & dock_bit else zero[:n]
                assert left == right == expected
                singles += 1
        assert (witness is None) == (seed == 0)
        # The control uses only the common direct-delivery rule.
        x = witness if seed else ("1011001001100000" * n)[:n*d]
        assert len(x) == n*d and not x.strip("01")
        expected = tuple(_forward(seed, x, side) for side in (False, True))
        assert (expected[0] != expected[1]) == bool(seed)
        assert probe(x) == expected
        n2, d2, again, w2 = make(seed)
        assert (n2, d2, w2, again(x)) == (n, d, witness, expected)
    print(f"13 pairs, 12 certificates, 1 control, {singles} single-site openings passed")


if __name__ == "__main__":
    _check()
