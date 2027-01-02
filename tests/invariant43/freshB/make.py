"""Build paired mechanical registration tasks without calling any learner."""
from collections import deque
from itertools import product
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent


def build(seed, negative):
    rng = Random(697241 + 701*seed + int(negative))
    mod = 3 if negative else rng.choice((4, 5, 6))
    slots = 4 if negative else rng.choice((5, 6))
    m = rng.randint(5, 7)
    rows, shifts = [], []
    for a in range(m):
        # One clutch per command, with independent gear travel and film feed.
        inc = [0]*4
        if a < 4:
            inc[a] = 1
        else:
            for i in rng.sample(range(4), 2):
                inc[i] = rng.choice((-1, 1))
        shifts.append(inc)
        row = list(range(slots))
        # Reverse a short section on the loop, or advance its whole rack.
        if a == 0:
            row = row[1:]+row[:1]
        else:
            j = rng.randrange(slots)
            k = (j+1+rng.randrange(2)) % slots
            row[j], row[k] = row[k], row[j]
        rows.append(row)
    starts = [rng.randrange(mod) for _ in range(4)]
    want = [0]*4
    film = list(range(slots))
    for _ in range(rng.randint(6, 10)):
        a = rng.randrange(m)
        want = [(x+y) % mod for x, y in zip(want, shifts[a])]
        film = [rows[a][x] for x in film]
    required = rng.sample(range(slots), rng.randint(3,slots))
    if negative:
        film[required[1]] = film[required[0]]
    n = 4*mod+slots
    labels = rng.sample(range(n), n)+[n]
    order = rng.sample(range(m), m)

    def encode(moves, target):
        goal = [n]*n
        for i, start in enumerate(starts):
            goal[i*mod+start] = i*mod + (start+target[i]) % mod
        for i in required:
            goal[4*mod+i] = 4*mod + film[i]
        tables = []
        for a in order:
            lookup = [i*mod+(x+v)%mod for i,v in enumerate(moves[a]) for x in range(mod)]
            tables.append(lookup + [4*mod+x for x in rows[a]])
        def rename(table):
            encoded = [n]*n
            for i, x in enumerate(table):
                encoded[labels[i]] = labels[x]
            return encoded
        return ' '.join(map(str,[n,m]+sum(map(rename, tables),[])+rename(goal)))

    # Re-gear the dials. Each replacement is exactly reversible over any modulus.
    old = encode(shifts,want)
    operations = []
    for _ in range(3):
        for dst in rng.sample(range(4),4):
            src = rng.choice([x for x in range(4) if x != dst])
            operations.append((dst,src,rng.choice((-1,1))))
    def mix(values):
        z = values[:]
        for dst,src,sign in operations:
            z[dst] = (z[dst]+sign*z[src]) % mod
        # Independent local guard. This also checks negative increments.
        undo = z[:]
        for dst,src,sign in reversed(operations):
            undo[dst] = (undo[dst]-sign*undo[src]) % mod
        assert undo == [v%mod for v in values]
        return z
    mixed = [mix(v) for v in shifts]
    assert any(sum(v!=0 for v in inc)>1 for inc in mixed[:4])
    # Check the coordinate change for every reading, not just the chosen goal.
    chart = {x:tuple(mix(list(x))) for x in product(range(mod),repeat=4)}
    assert len(set(chart.values())) == mod**4
    def plus(x,v):
        return tuple((a+b)%mod for a,b in zip(x,v))
    for x,y in chart.items():
        for a,b in zip(shifts,mixed):
            assert chart[plus(x,a)] == plus(y,b)
    return old, encode(mixed,mix(want))


def certify(line):
    # Exact breadth-first search of every specified starting position in parallel.
    n,m,*data = map(int,line.split())
    assert 8 <= n <= 48 and 3 <= m <= 7
    table = [bytes(data[i*n:i*n+n]).ljust(256,b'\0') for i in range(m)]
    goal = data[-n:]
    x = bytes(i for i in range(n) if goal[i]!=n)
    y = bytes(goal[i] for i in x)
    queue = deque([(x,'')])
    seen = {x}
    while queue:
        state, word = queue.popleft()
        if state == y:
            return word or '_'
        for i,row in enumerate(table):
            after = state.translate(row)
            if after not in seen:
                seen.add(after)
                assert len(seen) <= 60_000
                queue.append((after,word+chr(97+i)))
    return '-'


SERIALS = [(seed, False) for seed in
           (0,1,2,3,7,9,10,12,14,16,18,20,21,23,24,25,29,32,34,35)]
for index in range(4):
    SERIALS.insert(6*index+5,(index,True))
if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Python assertions required')
    old, new, gold = [], [], []
    for seed,negative in SERIALS:
        x,y = build(seed,negative)
        a,b = certify(x),certify(y)
        assert x!=y and a==b and (a=='-')==negative
        old.append(x)
        new.append(y)
        gold.append(a)
    assert len(old)==24 and len(set(old+new))==48
    for name, lines in [('cases',old),('pairs',new),('answers',gold)]:
        (HERE/(name+'.txt')).write_text(''.join(line+'\n' for line in lines))
