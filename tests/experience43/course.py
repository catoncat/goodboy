"""A fixed public curriculum. Train on 100, revise only on the next 24."""
from random import Random
from pathlib import Path

def world(k, rng):
    n = rng.randrange(8, 19)
    m = rng.randrange(3, 7)
    moves = []
    for _ in range(m):
        # Independent sensors or remappings. Mix regular and exceptional
        # buttons without teaching the solver which description is in force.
        kind = rng.choice(("pair", "project", "pair", "cycle", "plain", "project"))
        a = list(range(n))
        p = rng.sample(a, n)
        if kind == "pair":
            for i in range(0, len(p)-1,2):
                a[p[i]], a[p[i+1]] = p[i+1], p[i]
        elif kind == "project":
            keep = p[:rng.randrange(2,n-1)]
            for u in set(p) - set(keep):
                a[u] = rng.choice(keep)
        elif kind == "cycle":
            for i in range(0,len(p)-2,3):
                u,v,w = p[i:i+3]
                a[u],a[v],a[w] = v,w,u
        else:
            a = [rng.randrange(n) for i in range(n)]
        moves.append(a)
    g = list(range(n))
    for _ in range(rng.randrange(3, 8) if k<100 else rng.randrange(6, 11)):
        move = rng.choice(moves)
        g = [move[v] for v in g]
    return ' '.join(map(str, [n,m]+sum(moves, [])+g))

def data():
    rng=Random(86947)
    return [world(i,rng) for i in range(124)]

if __name__ == '__main__':
    print(*data(), sep='\n')
