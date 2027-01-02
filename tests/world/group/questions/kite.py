"""Harbor lights. A lit buoy sends beams and blocks beams from beyond it.

A dark buoy reports any incoming beam. Some receivers on the second
installation lose a coincident pair of pulses. Travel time depends on
direction, and the two receiver circuits can have different delays.
"""


def _layout(seed):
    n = 8 + (13 * seed + 4) % 41
    d = 2 + (5 * seed + 1) % 7
    model = (seed - 1) % 12 if seed else 0
    # Time per hop clockwise and counterclockwise, then the required
    # difference between the two travel times at a coincidence.
    cw, ccw, skew = (
        (1, 1, 0), (1, 1, 1), (2, 1, 0), (1, 2, 0),
        (1, 1, 0), (1, 1, -1), (2, 1, 0), (1, 2, -1),
        (1, 1, -2), (2, 1, 0), (3, 2, 0), (1, 2, 1),
    )[model]
    reach = min(3 + seed % 4, (n - 1) // 2)
    pitch = (1, 1, 3)[model // 4]
    first = (seed // 2) % pitch
    # Adjacent stretches of coast may use different wiring.
    span = n if seed % 3 == 1 else 2 + seed % 5
    jump = 1 + (seed // 3) % (d - 1)
    ports = []
    for i in range(n):
        a = (seed * 7 + (seed >> 8) + i // span) % d
        ports.append((a, (a + jump) % d))
    # A shared lamp goes dark if both direction switches are set.
    shared = model >= 4
    return n, d, reach, cw, ccw, skew, pitch, first, ports, shared


def _crossing(layout):
    n, d, reach, cw, ccw, skew, pitch, first, ports, _ = layout
    target = first + ((n // pitch - 1) // 2) * pitch
    for left in range(1, reach + 1):
        for right in range(1, reach + 1):
            if cw * left - ccw * right == skew:
                west, east = (target - left) % n, (target + right) % n
                bits = ['0'] * (n * d)
                bits[west * d + ports[west][0]] = '1'
                bits[east * d + ports[east][1]] = '1'
                return ''.join(bits), target
    raise AssertionError('no coincidence in range')


def make(seed):
    layout = _layout(seed)
    n, d, reach, cw, ccw, skew, pitch, first, ports, shared = layout
    dark = '0' * d

    def probe(x):
        lamps = [x[i:i+d] for i in range(0, n*d, d)]
        forward = [0] * n
        reverse = [0] * n
        for i, lamp in enumerate(lamps):
            if lamp == dark:
                continue
            a, b = ports[i]
            if shared and lamp[a] == lamp[b]:
                continue
            for channel, step, arrivals in ((a, 1, forward), (b, -1, reverse)):
                if lamp[channel] == '0':
                    continue
                for hops in range(1, reach + 1):
                    j = (i + step * hops) % n
                    if lamps[j] != dark:
                        break
                    arrivals[j] = hops
        before = ['1' if a or b else '0' for a, b in zip(forward, reverse)]
        after = before.copy()
        if seed:
            for j in range(first, n, pitch):
                a, b = forward[j], reverse[j]
                if a and b and cw * a - ccw * b == skew:
                    after[j] = '0'
        return ''.join(before), ''.join(after)

    return n, d, probe, _crossing(layout)[0] if seed else None


def _reference(seed, x):
    """Read outward from each receiver, independently of beam propagation."""
    n, d, limit, cw, ccw, skew, pitch, first, ports, shared = _layout(seed)
    on = [{k for k in range(d) if x[d*i+k] == '1'} for i in range(n)]
    left, right = [], []
    for j in range(n):
        times = []
        if not on[j]:
            for source_side, channel, rate, delay in ((-1, 0, cw, 0), (1, 1, ccw, skew)):
                for distance in range(1, limit + 1):
                    i = (j + source_side * distance) % n
                    if on[i]:
                        if (ports[i][channel] in on[i] and
                                (not shared or ports[i][1-channel] not in on[i])):
                            times.append(distance * rate + delay)
                        break
        loss = (seed != 0 and (j - first) % pitch == 0 and
                len(times) == 2 and times[0] == times[1])
        left.append('1' if times else '0')
        right.append('1' if times and not loss else '0')
    return ''.join(left), ''.join(right)


def _check():
    singles = 0
    shapes = set()
    for seed in range(13):
        n, d, probe, witness = make(seed)
        assert 8 <= n <= 48 and 2 <= d <= 8 and (n, d) not in shapes
        shapes.add((n, d))

        def verify(x, different=False):
            assert type(x) is str and len(x) == n*d and set(x) <= {'0', '1'}
            answer = probe(x)
            assert type(answer) is tuple and len(answer) == 2
            assert all(type(s) is str and len(s) == n and set(s) <= {'0', '1'}
                       for s in answer)
            assert answer == _reference(seed, x), (seed, x, answer)
            assert (answer[0] != answer[1]) == different, (seed, x, answer)
            return answer

        blank = '0' * (n*d)
        verify(blank)
        verify('1' * (n*d))
        for i in range(0, n*d, d):
            for mask in range(1, 1 << d):
                verify(blank[:i] + format(mask, '0%db' % d) + blank[i+d:])
                singles += 1

        crossing, target = _crossing(_layout(seed))
        assert (witness is None) == (seed == 0)
        opening = witness if seed else crossing
        a, b = verify(opening, bool(seed))
        assert a[target] == '1' and b[target] == ('0' if seed else '1')
        assert sum(u != v for u, v in zip(a, b)) == int(bool(seed))
        assert probe(opening) == (a, b)
        # Keep both sources occupied, but turn one away from the receiver.
        # The remaining beam must still be detected on both installations.
        for k, bit in enumerate(opening):
            if bit == '1':
                other = k // d * d + (k % d + 1) % d
                control = list(opening)
                control[k], control[other] = '0', '1'
                l, r = verify(''.join(control))
                assert l[target] == r[target] == '1'
    print('PASS: 13 pairs, 12 witnesses, 1 identical pair, 26 two-site controls,',
          singles, 'single-site openings, all empty and full controls')


if __name__ == '__main__':
    _check()
