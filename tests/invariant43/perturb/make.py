"""A deterministic, per-line metamorphic stress generator. No test answers."""
from collections import deque
from hashlib import sha256
from random import Random
import sys


def mandatory(rows, s, t, mask):
    # Minimum number of letters from mask on any s-to-t walk.
    n = len(rows[0])
    dist = [n] * n
    dist[s] = 0
    todo = deque([s])
    while todo:
        u = todo.popleft()
        for a, row in enumerate(rows):
            v = row[u]
            d = (mask >> a) & 1
            if dist[u] + d < dist[v]:
                dist[v] = dist[u] + d
                if d:
                    todo.append(v)
                else:
                    todo.appendleft(v)
    return dist[t]


def change(line):
    raw = list(map(int, line.split()))
    n, m = raw[:2]
    if not (2 <= n <= 64 and 2 <= m <= 12 and len(raw) == 2+n*(m+1)):
        raise ValueError('wrong shape')
    rows = [raw[2+i*n:2+(i+1)*n] for i in range(m)]
    goals = raw[-n:]
    if any(not 0 <= u < n for row in rows for u in row) or any(not 0 <= u <= n for u in goals):
        raise ValueError('bad symbol')
    rng = Random(sha256(b'held-rewrite-270102-r1' + bytes(raw)).digest())
    extra = min(64-n, max(6, (n+2)//3))
    pending = [s for s, t in enumerate(goals) if t < n and s != t]
    rng.shuffle(pending)
    # Keep part of the budget for splitting the original graph.
    room = extra // 2
    clocks = []
    if pending and room >= 2:
        # Use several old obligations. Prefer a proper subalphabet, then
        # the harder threshold. No collective solution search.
        masks = list(range(1, 1 << m))
        if len(masks) > 127:
            masks = rng.sample(masks[:-1], 126) + [masks[-1]]
        rng.shuffle(masks)
        best = {}
        for mask in masks:
            for s in pending[:4]:
                distance = mandatory(rows, s, goals[s], mask)
                if 0 < distance < n:
                    best[mask] = max(distance, best.get(mask, 0))
        if not best:
            # A constraint with distinct endpoints always excludes epsilon.
            best[(1 << m)-1] = 1
        for mask in sorted(best, key=lambda a: (bin(a).count('1'), -best[a])):
            if room < 2:
                break
            h = min(3, room - 1, best[mask])
            clocks.append((mask, h))
            room -= h + 1
    used = sum(h+1 for _, h in clocks)
    copies = extra - used
    # Old targets must have singleton fibres in the active graph. A copy
    # outside that graph may be a fresh starting point but never a destination.
    targets = set(goals)
    splittable = [s for s in range(n) if s not in targets]
    rng.shuffle(splittable)
    voters = pending or splittable or list(range(n))
    reserve = int(not pending and copies > 0)
    base = list(range(n))
    for j in range(copies - reserve):
        if splittable and j % 2 == 0:
            base.append(splittable[(j//2) % len(splittable)])
        else:
            base.append(voters[j % len(voters)])
    fibres = [[i] for i in range(n)]
    for i in range(n, len(base)):
        if base[i] not in targets:
            fibres[base[i]].append(i)
    out = [[rng.choice(fibres[row[u]]) for u in base] for row in rows]
    # Redirect at least one nontrivial old incoming edge when there is one.
    for u in splittable:
        if len(fibres[u]) > 1:
            incoming = [(a, x) for a,row in enumerate(rows)
                        for x,v in enumerate(row) if v == u]
            if incoming:
                a, x = rng.choice(incoming)
                out[a][x] = fibres[u][-1]
    size = n + extra
    want = [goals[u] if goals[u] != n and (i < n or goals[u] != u) else size
            for i, u in enumerate(base)]
    for mask, h in clocks:
        start = len(want)
        for j in range(h+1):
            want.append(start+h)
            for a,row in enumerate(out):
                row.append(start+min(h, j+((mask>>a)&1)))
    if reserve:
        i = len(want)
        want.append(i)
        for row in out:
            row.append(i)
    assert len(want) == size and all(len(r) == size for r in out)
    # Blind the internal numbering, leaving the action alphabet untouched.
    order = rng.sample(range(size), size)
    label = [size] * (size+1)
    for i, old in enumerate(order):
        label[old] = i
    coded = [label[row[old]] for row in out+[want] for old in order]
    return ' '.join(map(str, [size, m] + coded))


if __name__ == '__main__':
    for line in sys.stdin:
        print(change(line))
