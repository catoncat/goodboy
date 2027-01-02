"""A frozen set of independent eight-switch instruments. No fitting or queries."""
from hashlib import sha256


class _Draw:
    """One private stream per candidate, independent of Python's random module."""
    def __init__(self, family, index, trial):
        self.key = f"tideglass/17/{family}/{index}/{trial}/".encode()
        self.pool = b""

    def __call__(self, limit):
        if not self.pool:
            self.key = self.pool = sha256(self.key).digest()
        x, *rest = self.pool
        self.pool = bytes(rest)
        return x * limit // 256

    def order(self, size):
        a = list(range(size))
        for i in range(size - 1, 0, -1):
            j = self(i + 1)
            a[i], a[j] = a[j], a[i]
        return a


def _bands(values):
    # Factory calibration. Keep tied levels together, even on a coarse scale.
    levels = sorted(set(values))
    if len(levels) < 4:
        return []
    cuts = []
    first = 1
    for i in (1, 2, 3):
        k = min(range(first, len(levels) - 3 + i),
                key=lambda k: abs(4 * sum(x < levels[k] for x in values)
                                  - i * len(values)))
        cuts.append(levels[k])
        first = k + 1
    return [sum(x >= cut for cut in cuts) for x in values]


def _delta(n, mode, draw):
    # Two tributaries with discrete sluice capacities and a shared outlet.
    split = n // 2 + (n % 2) * draw(2)
    w = [1 + draw(3) for _ in range(n)]
    a, b = sum(w[:split]), sum(w[split:])
    bias = draw(3) - 1
    def height(x):
        p = sum(w[i] for i in range(split) if x >> i & 1)
        q = sum(w[i] for i in range(split, n) if x >> i & 1)
        if mode == 0:                 # head with an overflow spillway
            return 2*p + q - max(0, p + q - (a+b)//2 - bias)
        if mode == 1:                 # two-way pressure relief
            return abs(2*p - 2*q + bias)
        if mode == 2:                 # joint throughput
            return (p + 1) * (q + 1)
        if mode == 3:                 # throttling above a joint level
            return p + 2*q - 3*max(0, p + q - (a+b)//2 - bias)
        if mode == 4:                 # distance from a design point
            return (2*p-a+bias)**2 + 2*(2*q-b-bias)**2
        return 3*min(p, q+1) + max(p, q+1) - abs(p-q+bias)
    return _bands([height(x) for x in range(1 << n)])


def _reef(n, mode, draw):
    # Occupied sites on an irregular undirected reef. Masks encode neighbours.
    adj = [0] * n
    def join(i, j):
        adj[i] |= 1 << j
        adj[j] |= 1 << i
    for i in range(1, n):
        join(i, i-1 if draw(3) else draw(i))
    for _ in range(draw(n//2 + 1)):
        i = draw(n)
        join(i, (i+1+draw(n-1)) % n)
    def read(x):
        if mode == 0:                 # size of largest occupied island
            left = x
            largest = 0
            while left:
                wave = left & -left
                size = 0
                while wave:
                    v = wave & -wave
                    left ^= v
                    wave = (wave ^ v) | (adj[v.bit_length()-1] & left)
                    size += 1
                largest = max(largest, size)
            return largest
        if mode == 1:                 # exposed boundaries of both phases
            return sum((a & ~x).bit_count() for i,a in enumerate(adj) if x >> i & 1)
        if mode == 2:                 # intact bonds plus isolated material
            return sum(1 + (a & x).bit_count() for i,a in enumerate(adj) if x >> i & 1)
        if mode == 3:                 # one pulse of growth and erosion
            return sum((a & x).bit_count() + (x >> i & 1) >= 2
                       for i,a in enumerate(adj))
        if mode == 4:                 # minority pockets versus reinforced sites
            return sum((1 if (a & x) else -2) for i,a in enumerate(adj) if x >> i & 1)
        # Every active site supplies one unit to each adjacent vacancy.
        # Receivers saturate after two units. Occupied sites retain one unit.
        return x.bit_count() + sum(min(2, (a & x).bit_count()) for i,a in enumerate(adj)
                                   if not (x >> i & 1))
    return _bands([read(x) for x in range(1 << n)])


def _drum(n, mode, draw):
    # A serial four-position drum. At each station one of two cams engages.
    start = draw(4)
    steps = []
    for i in range(n):
        k = draw(4)
        r = 1 + draw(2)
        if mode == 0:
            pair = [(s, (k-s) % 4) for s in range(4)]
        elif mode == 1:
            pair = [(max(0, s-1), min(3, s+r)) for s in range(4)]
        elif mode == 2:
            pair = [(s, (s+r) % 4 if s != k else (s-1) % 4) for s in range(4)]
        elif mode == 3:
            pair = [((s+1) % 4, (k-s) % 4 if i % 2 else (s+r+1) % 4)
                    for s in range(4)]
        elif mode == 4:               # swap neighbouring detents
            pair = [(s, (k+1) % 4 if s == k else k if s == (k+1) % 4 else s)
                    for s in range(4)]
        else:                         # intermittent lock, lost steps possible
            pair = [(s if s == k else (s+1) % 4, (s-r) % 4) for s in range(4)]
        steps.append(pair)
    def run(x):
        s = start
        for i, pair in enumerate(steps):
            s = pair[s][x >> i & 1]
        return s
    return [run(x) for x in range(1 << n)]


def _relay(n, mode, draw):
    # Two sensors share some inputs. A small independent interlock can
    # exchange wires, invert a rail, or unlock a different response.
    gate = 4 if n == 8 and mode in (0, 3, 4) else min(n-3, 1 + draw(4))
    size = n - gate
    mid = (size+1)//2
    u = (1 << mid) - 1
    v = (1 << size) - (1 << (mid - draw(2)))
    if mode == 4:
        u |= 1 << (size-1)
    def read(x):
        a, b = (x & u).bit_count(), (x & v).bit_count()
        h, j = u.bit_count(), v.bit_count()
        latch = x >> size
        if mode == 0:
            p, q = 2*a >= h, 2*b > j
            return 2*p + (q ^ (latch == 0))
        if mode == 1:
            p, q = a % 2, b == 1
            return (2*p + q) ^ (3 if latch == 0 else 0)
        if mode == 2:
            p, q = a == h, 2*b >= j
            return 2*q+p if latch.bit_count() == 1 else 2*p+q
        if mode == 3:
            p, q = a == 1, b % 2
            return (2*p + q + (latch == 0)) % 4
        if mode == 4:
            p, q = 2*a > h, 0 < b < j
            return 2*(p ^ (q and latch == 0)) + q
        p, q = a > 0, b == j
        return 2*(p ^ (latch == 0)) + (q ^ (latch == (1 << gate)-1))
    return [read(x) for x in range(1 << n)]


def _make(family, rule, index):
    n = (4,4,5,5,5,6,6,6,6,6,7,7,7,7,7,7,7,8,8,8,8,8,8,8)[index]
    if index == 0 and family in ("Delta", "Drum"):
        n = 3
    mode = index % 6
    for trial in range(256):
        draw = _Draw(family, index, trial)
        local = rule(n, mode, draw)
        if not local or min(local.count(c) for c in range(4))*32 < len(local):
            continue
        if max(local.count(c) for c in range(4))*8 > 5*len(local):
            continue
        if any(all(y == local[x ^ (1 << i)] for x,y in enumerate(local))
               for i in range(n)):
            continue
        pins, flip, labels = draw.order(8)[:n], draw(1 << n), draw.order(4)
        def mount(x):
            return flip ^ sum(((x >> pin) & 1) << i for i,pin in enumerate(pins))
        return bytes(labels[local[mount(x)]] for x in range(256))
    raise ValueError((family, index, mode))


def tasks() -> list[tuple[str, bytes]]:
    """The byte at offset x is the reading at switch word x, LSB first."""
    return [(family, _make(family, rule, i))
            for family, rule in (("Delta", _delta), ("Reef", _reef),
                                 ("Drum", _drum), ("Relay", _relay))
            for i in range(24)]


def _validate():
    import collections, hashlib, re, statistics, sys
    if not __debug__:
        raise RuntimeError("Run validation without -O")
    cases = tasks()
    assert type(cases) is list and len(cases)==96 and cases == tasks()
    assert len({t for _, t in cases}) == 96
    assert sorted(collections.Counter(f for f,t in cases).values()) == [24]*4
    sigs = {}
    dist = collections.defaultdict(list)
    digest=hashlib.sha256()
    for ix,item in enumerate(cases):
        assert type(item) is tuple and len(item)==2
        f,t=item
        assert type(f) is str and re.fullmatch(r'[A-Za-z0-9_]+', f) and type(t) is bytes and len(t)==256 and set(t)==set(range(4))
        digest.update(f.encode()+bytes([0])+t)
        hist=tuple(sorted(t.count(c) for c in range(4)))
        flips = [sum(t[x]!=t[x^(1<<i)] for x in range(256) if not x>>i&1) for i in range(8)]
        dep = [i for i,v in enumerate(flips) if v]
        reduced=[t[sum((x>>j&1)<<i for j,i in enumerate(dep))] for x in range(1<<len(dep))]
        # Invariants for any signed relabelling of inputs and permutation of outputs
        profile = tuple(sorted((m.bit_count(),sum(y!=reduced[x^m] for x,y in enumerate(reduced)))
                               for m in range(1,len(reduced))))
        sig=(hist,profile)
        assert sig not in sigs, (f, ix % 24)
        sigs[sig]=(f,ix%24)
        dist[f].append((len(dep),hist[0],hist[-1],sum(flips)/128/len(dep),min(v for v in flips if v)))
    print('Python',sys.version.split()[0],'/ two identical calls / 96 unique tables / 4 x 24')
    print('All rows are (ASCII family, bytes[256]), all four codes present.')
    print('Distinct cube invariants:',len(sigs))
    print('SHA-256 of concatenated (family ASCII, NUL, 256 raw bytes):',digest.hexdigest())
    for f,rows in list(dist.items())+[('ALL',sum(dist.values(),[]))]:
        n,small,big,edge,weak=zip(*rows)
        print(f, 'support 3..8 =',*(n.count(k) for k in range(3,9)), '| 5..8 =',sum(i>=5 for i in n),
              '| code frequency range =',min(small),max(big),'of 256')
        print('  active-edge disagreement min/median/max =',*(f'{v:.3f}' for v in (min(edge),statistics.median(edge),max(edge))),
              '| weakest pin changes <= 8 of 128 pairs on',sum(v<=8 for v in weak),'tables')
    assert sum(r[0]>=5 for rows in dist.values() for r in rows)==88 and len(sigs)==96
    print('PASS')


if __name__ == "__main__":
    _validate()
