"""Two independent physical models. Run without arguments to print the worlds."""
from random import Random


def carousels(r, index):
    # Consecutive arcs of a circular installation share some of their slots.
    # Each drive advances the samples in its local arc by one in its own direction.
    n = 8 + index % 5
    drives = 4 + (index // 4) % 2
    moves = []
    for j in range(drives):
        begin = j * n // drives
        arc = [(begin + k) % n for k in range(r.randint(4, min(6, n-1)))]
        if r.randrange(2):
            arc.reverse()
        moved = list(range(n))
        for x, y in zip(arc, arc[1:] + arc[:1]):
            moved[x] = y
        moves.append(moved)
    return moves


def shuttles(r, index):
    # A broadcast pulse moves every shuttle by one free cell. Collision
    # avoidance is local. The starts describe alternatives, not simultaneous carts.
    w, h = 5 + index % 3, 4 + (index // 3) % 2
    fixtures = set(r.sample([(x, y) for x in range(1, w-1) for y in range(h)],
                            2 + index % 4))
    cells = [(x, y) for y in range(h) for x in range(w) if (x, y) not in fixtures]
    ordinal = {cell: i for i, cell in enumerate(cells)}
    return [[ordinal.get((x + dx, y + dy), i) for i, (x, y) in enumerate(cells)]
            for dx, dy in [(1, 0), (0, -1), (-1, 0), (0, 1)]]


def task(maker, index):
    r = Random((19560218 if maker == carousels else 803422) + index)
    moves = maker(r, index)
    n = len(moves[0])
    # Work order generated on the physical installation, before the labels
    # are assigned. No witness, sequence length, map or family tag is exported.
    goal = list(range(n))
    cycles = 6 + index % 2 if maker == shuttles else 5 + index % (7 - len(moves))
    for _ in range(cycles):
        motion = r.choice(moves)
        goal = [motion[t] for t in goal]
    if index % 3 == 1:
        for i in r.sample(range(n), n // 4):
            goal[i] = n
    tag = r.sample(range(n), n) + [n]
    def rename(row):
        relocated = [None] * n
        for i in range(n):
            relocated[tag[i]] = tag[row[i]]
        return relocated
    r.shuffle(moves)
    return [rename(row) for row in moves], rename(goal)


def line(moves, goal):
    fields = [len(goal), len(moves)] + [v for row in moves for v in row] + goal
    return ' '.join(map(str, fields))


if __name__ == '__main__':
    for maker in (carousels, shuttles):
        for index in range(16):
            print(line(*task(maker, index)))
