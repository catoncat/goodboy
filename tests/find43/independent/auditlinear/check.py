"""Run with Python 3.8+ and the two frozen sources. No compiler needed."""
import hashlib
from collections import Counter
from itertools import combinations, product
from math import comb
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
EX = {'clearing': HERE.parent/'heldstream', 'event_charges': HERE.parents[3]/'examples'}
MOD = 1 << 32
MASK = MOD - 1


def rate(a, b, c, d):
    home, away = a >> 1, b >> 1
    if home == away or c >> 1 != away or d >> 1 != home:
        return 0
    return 27500 + ((a ^ b) & 1)*6250 + ((b ^ c) & 1)*12500 + ((c ^ d) & 1)*3750


def charge(opening, confirm, refund):
    if refund != 3 or confirm != 2:
        return 0
    return 7 if opening == 0 else 11 if opening == 1 else 0


def factor(rows):
    """Exact row factorization C B, using only odd modular inverses."""
    rem = [list(row) for row in rows]
    coords = [[] for row in rows]
    basis, valuations = [], []
    while True:
        pivot = min(((x & -x, i, j) for i, r in enumerate(rem)
                     for j, x in enumerate(r) if x), default=None)
        if pivot is None:
            break
        power, i, j = pivot
        b = rem[i][:]
        basis.append(b)
        valuations.append(power.bit_length()-1)
        modulus = MOD // power
        inv = pow(b[j] // power, -1, modulus)
        for r, co in zip(rem, coords):
            assert r[j] % power == 0
            q = (r[j] // power * inv) % modulus
            co.append(q)
            if q:
                for h, v in enumerate(b):
                    r[h] = (r[h] - q*v) & MASK
            assert not r[j]
    for r, co in zip(rows, coords):
        assert lin(co, basis) == list(r)
    return coords, basis, sorted(Counter(valuations).items())


def lin(v, matrix):
    out = [0] * len(matrix[0])
    for i, x in enumerate(v):
        if x:
            for j, y in enumerate(matrix[i]):
                out[j] += x*y
    return [x & MASK for x in out]


def build(a, k, table):
    # Each row of B is a function on the remaining suffixes, in lexical order.
    B, plan, prefixes = [table], [], [[1]]
    for d in range(1, k+1):
        n = a ** (k-d)
        slices = [b[x*n:(x+1)*n] for b in B for x in range(a)]
        if d < k:
            C, B, val = factor(slices)
        else:
            C, B, val = slices, [[1]], []
        T = [C[x::a] for x in range(a)]
        plan.append(T)
        prefixes = [lin(p, t) for p in prefixes for t in T]
        rows = [tuple(table[i:i+n]) for i in range(0, len(table), n)]
        for p, row in zip(prefixes, rows):
            assert lin(p, B) == list(row)
        if d < k:
            print(f'  d={d} cut={len(rows)}x{n} distinct_nonzero={len(set(rows)-{(0,)*n})}'
                  f' width={len(B)} v2_counts={val}')
    return plan


def explicit(a, k, table):
    """Second certificate: small integer moments from NOTES.md."""
    widths = [1, 8, 36, 8, 1] if k == 4 else [1, 1, 1, 1]
    plan = [[[[0]*m for _ in range(n)] for _ in range(a)]
            for n, m in zip(widths, widths[1:])]
    if k == 3:
        for i, x, weight in [(0, 0, 7), (0, 1, 11), (1, 2, 1), (2, 3, 1)]:
            plan[i][x][0][0] = weight
    else:
        pairs = [(h, w) for h in range(4) for w in range(4) if h != w]
        for x in range(8):
            plan[0][x][0][x] = 1
            plan[3][x][x][0] = 1
            for i, (h, w) in enumerate(pairs):
                if x >> 1 != w:
                    continue
                v = x & 1
                for u in (0, 1):
                    plan[1][x][2*h+u][3*i:3*i+3] = [1, u ^ v, v]
                for t in (0, 1):
                    weights = [27500 + 12500*v + 3750*(v ^ t), 6250, 12500*(1-2*v)]
                    for j, weight in enumerate(weights):
                        plan[2][x][3*i+j][2*h+t] = weight & MASK
    current = [[1]]
    for T in plan:
        current = [lin(p, t) for p in current for t in T]
    assert [v[0] for v in current] == table
    print('  independent integer certificate OK', widths[1:-1])
    return widths[1:-1]


def exercise(a, k, fn, plan):
    # S[0] is the literal 1. S[k] is the displayed total.
    S = [[1]] + [[0]*len(t[0][0]) for t in plan]
    log = []

    def step(raw):
        if raw is None:
            if not log:
                return
            x, sign = log.pop(), -1
            order = range(k)
        else:
            x, sign = raw % a, 1
            log.append(x)
            order = reversed(range(k))
        for d in order:
            for j, delta in enumerate(lin(S[d], plan[d][x])):
                S[d+1][j] = (S[d+1][j] + sign*delta) & MASK

    def empty():
        assert not log and all(not any(v) for v in S[1:])

    rng = Random(20270101)
    for case in range(32):
        for _ in range(36):
            step(None if len(log) >= 13 or rng.randrange(5) < 2 else rng.getrandbits(32))
            assert S[k][0] == sum(fn(*w) for w in combinations(log, k)) & MASK
        while log:
            step(None)
        step(None)
        empty()
    n = 30 if k == 4 else 900
    blocks = [0, 2, 0] if k == 4 else [0, 2, 3]
    for x in blocks:
        for _ in range(n):
            step(x)
    exact = 27500*n*n*comb(n, 2) if k == 4 else 7*n**3
    assert exact > MASK and S[k][0] == exact & MASK
    print(f'  batch checks=1152 overflow={exact}->{S[k][0]}', end='')
    while log:
        step(None)
    empty()
    print(' full rollback OK')


def check(name, digest, a, k, fn):
    assert hashlib.sha256((EX[name] / (name+'.boy')).read_bytes()).hexdigest() == digest
    table = [fn(*w) for w in product(range(a), repeat=k)]
    print(name, 'source SHA-256 OK, tuples =', len(table))
    plan = build(a, k, table)
    exercise(a, k, fn, plan)
    widths = [len(t[0][0]) for t in plan[:-1]]
    assert widths == explicit(a, k, table)
    print('  extra u32 =', sum(widths))
    return widths


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable verification')
    c = check('clearing', 'da05f10604fa1d4c8e65fb0ba09dba255d4ce1c6f0ae624efb737171dac6ad78', 8, 4, rate)
    e = check('event_charges', 'fc826e96925f7b8a99cc5cb2dc740620f250a2a2ff373e2b27c7bc2105cc1c84', 4, 3, charge)
    assert sum(c+e) <= 63
    print('PASS combined =', sum(c+e), 'of 63')
