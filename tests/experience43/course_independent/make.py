"""Offline issuer. The same 100 numeric specifications are printed on every run."""
from random import Random


def calendar(r):
    # A rotating shift plan. Dispatch can advance to the next available
    # handover, round to the current block start, or move by one full period.
    period = r.randrange(3, 7)
    n = period * r.randrange(3, 6)
    handovers = set(r.sample(range(n), r.randrange(n // 3, n // 2 + 1)))
    delays = r.sample(range(1, n), 2)
    days = range(n)
    return [[(d + k) % n for d in days] for k in delays] + [
        [next((d + t) % n for t in range(n) if (d + t) % n in handovers)
         for d in days],
        [(d // period) * period for d in days],
    ]


def cisterns(r):
    # Water levels in two connected tanks. Transfers stop when the source
    # empties or the destination becomes full.
    a, b = r.randrange(3, 6), r.randrange(3, 6)
    dx, dy = r.randrange(1, a), r.randrange(1, b)
    levels = [(x, y) for x in range(a + 1) for y in range(b + 1)]
    def one(x, y):
        i, j = min(x, b-y, dx), min(y, a-x, dy)
        return [(min(x+dx, a), y), (x, max(y-dy, 0)),
                (x-i, y+i), (x+j, y-j), (max(x-1, 0), min(y+1, b))]
    return [list(col) for col in zip(*([v * (b+1) + w for v, w in one(x, y)]
                                       for x, y in levels))]


def cast(r):
    # Numbered roles on stage. Each cue exchanges two or three disjoint
    # pairs, or cycles a short list of individual performers.
    n = r.randrange(7, 12)
    moves = []
    for j in range(r.randrange(3, 6)):
        row = list(range(n))
        if j % 2:
            people = r.sample(row, 2 * r.randrange(2, 4))
            for u, v in zip(people[::2], people[1::2]):
                row[u], row[v] = v, u
        else:
            people = r.sample(row, r.randrange(3, 6))
            for u, v in zip(people, people[1:]+people[:1]):
                row[u] = v
        moves.append(row)
    return moves


def display(r):
    # A narrow sign remembers lit and dark columns. Inserting at either end
    # discards a column. A stencil inverts a particular subset of lamps.
    w = r.randrange(3, 6)
    n = 2**w
    stencil = r.randrange(1, n)
    return [[(2*x+r0) % n for x in range(n)] for r0 in (0, 1)] + [
        [x//2 + n//2 for x in range(n)],
        [int(f'{x:0{w}b}'[::-1], 2) for x in range(n)],
        [x ^ stencil for x in range(n)],
    ]


def workflow(r):
    # Every unit follows a documented path through a work centre. At each
    # station a global instruction can hold, advance, redo or divert the unit.
    n = r.randrange(10, 21)
    instructions = []
    for j in range(r.randrange(3, 6)):
        row = []
        for i in range(n):
            choices = (i, (i+1) % n, max(0, i-1), r.randrange(n))
            row.append(r.choice(choices))
        instructions.append(row)
    return instructions


BUILD = calendar, cisterns, cast, display, workflow
# Serial numbers retained solely for the offline workload-size check.
SERIALS = [
    [0, 1, 2, 4, 6, 7, 8, 10, 11, 12, 16, 17, 18, 19, 21, 22, 23, 26, 28, 29],
    [1, 2, 3, 4, 5, 11, 13, 14, 16, 19, 20, 23, 25, 26, 28, 29, 30, 31, 32, 33],
    [0, 2, 3, 4, 5, 8, 10, 11, 12, 13, 15, 16, 18, 19, 20, 21, 23, 26, 28, 29],
    [0, 1, 2, 3, 4, 5, 7, 8, 10, 11, 12, 13, 14, 17, 18, 19, 20, 21, 22, 23],
    [0, 2, 3, 6, 7, 16, 18, 20, 21, 23, 28, 29, 31, 32, 36, 38, 41, 45, 46, 47],
]


def specification(family, serial):
    r = Random(2000003 + family * 100003 + serial)
    buttons = BUILD[family](r)
    n = len(buttons[0])
    goal = list(range(n))
    for _ in range(r.randrange(5, 10)):
        f = r.choice(buttons)
        goal = [f[i] for i in goal]
    labels = r.sample(range(n), n)
    def code(row):
        renamed = [0] * n
        for i, j in enumerate(row):
            renamed[labels[i]] = labels[j]
        return renamed
    buttons = [code(row) for row in buttons]
    r.shuffle(buttons)
    goal = code(goal)
    for j in r.sample(range(n), r.choice((0, n//5, n//3))):
        goal[j] = n
    return ' '.join(map(str, [n, len(buttons)] + sum(buttons, []) + goal))


if __name__ == '__main__':
    # Rotate the five families within each round. Every 10th snapshot
    # contains the same number of tasks from every family.
    for i in range(20):
        for j in range(5):
            f = (i + j) % 5
            print(specification(f, SERIALS[f][i]))
