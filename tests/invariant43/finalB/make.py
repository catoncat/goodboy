"""Generate two compatible representations of a batch workflow migration."""
from itertools import product
from random import Random
from math import prod
from pathlib import Path

BASE = Path(__file__).resolve().parent


def build(seed, impossible):
    r = Random(63901999 + seed*1049 + int(impossible))
    m = r.choice([3, 4] if impossible else [5, 6, 7])
    dims = [3]*3 if impossible else [r.choice((3,4)) for _ in range(6)]
    rules, sources, targets = [], [], []
    script = []
    for _ in range(r.randint(7, 11)):
        script.append(r.choice([a for a in range(m) if not script or a != script[-1]]))
    for j,d in enumerate(dims):
        # Each shared event moves records in one old status into another.
        # Other statuses in that field do not change.
        rows = []
        for a in range(m):
            before, after = r.sample(range(d), 2)
            row = list(range(d))
            if impossible or j == a%len(dims) or r.randrange(3):
                row[before] = after
            rows.append(row)
        rules.append(rows)
        start = r.sample(range(d), d if impossible else r.randint(2, d))
        sources.append(start)
        result = list(range(d))
        for a in script:
            result = [rows[a][v] for v in result]
        if impossible and j == 0:
            # Every non-empty action sequence must merge at least one pair.
            result = [(i+1)%d for i in range(d)]
        targets.append(result)
    order = r.sample(range(m),m)
    part = r.sample(range(len(dims)),len(dims))

    def encode(groups):
        n = sum(prod(dims[i] for i in group) for group in groups)
        ids = r.sample(range(n),n)
        transitions = [[-1]*n for _ in range(m)]
        goal = [n]*n
        offset = 0
        for group in groups:
            local = list(product(*(range(dims[i]) for i in group)))
            index = dict(zip(local,ids[offset:offset+len(local)]))
            offset += len(local)
            for x,code in index.items():
                for a in range(m):
                    y = tuple(rules[i][a][v] for i,v in zip(group,x))
                    transitions[a][code] = index[y]
            # A sparse set of tuples covering each declared source in each
            # constituent workflow suffices. Do not require all combinations.
            width = max(len(sources[i]) for i in group)
            cover = [tuple(sources[i][k % len(sources[i])] for i in group)
                     for k in range(width)]
            assert len(set(cover)) == width
            for column,i in enumerate(group):
                assert {x[column] for x in cover} == set(sources[i])
                # Projection really commutes with each action at every state.
                projected = {c:v[column] for v,c in index.items()}
                for x,code in index.items():
                    for a in range(m):
                        assert projected[transitions[a][code]] == rules[i][a][x[column]]
            for x in cover:
                want = tuple(targets[i][v] for i,v in zip(group,x))
                goal[index[x]] = index[want]
        assert offset == n and 8 <= n <= 48
        return ' '.join(map(str,[n,m]+sum([transitions[a] for a in order],[])+goal))

    simple = encode([(i,) for i in range(len(dims))])
    joint = encode([part[i:i+2] for i in range(0,len(part),2)])
    return simple, joint


def shortest(line):
    """Exact on all constrained starts. Saturation proves nonexistence."""
    n,m,*table = map(int,line.split())
    moves = [bytes(table[a*n:a*n+n]).ljust(256,b'\x00') for a in range(m)]
    goals = table[-n:]
    start = bytes(i for i,v in enumerate(goals) if v != n)
    target = bytes(goals[i] for i in start)
    paths = {start:''}
    frontier = [start]
    while frontier:
        following = []
        for state in frontier:
            if state == target:
                return paths[state] or '_'
            for a,move in enumerate(moves):
                y = state.translate(move)
                if y not in paths:
                    paths[y] = paths[state] + chr(97+a)
                    following.append(y)
        assert len(paths) < 200_000
        frontier = following
    return '-'


SAMPLES = [(i,False) for i in
           (0,7,8,9,13,18,21,26,38,41,49,59,62,64,67,68,71,72,73,77)]
for pos, serial in enumerate((3,5,8,14)):
    SAMPLES.insert(6*pos+5,(serial,True))
if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Python assertions required')
    originals, joint, gold = [], [], []
    for seed, negative in SAMPLES:
        a,b = build(seed, negative)
        x,y = shortest(a),shortest(b)
        assert a != b and (x == '-') == negative and x == y
        originals.append(a)
        joint.append(b)
        gold.append(x)
    assert len(set(originals+joint)) == 2*len(SAMPLES) == 48
    for name,lines in [('cases',originals),('pairs',joint),('answers',gold)]:
        (BASE/(name+'.txt')).write_text(''.join(line+'\n' for line in lines))
