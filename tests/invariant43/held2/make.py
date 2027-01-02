"""Anonymous finite transformations. No search or learner is needed to replay."""
from itertools import combinations
from random import Random


def calibrate(r):
    # Every button gives a new monotone calibration of the same ordered scale.
    n = r.randint(17, 38)
    rows = []
    for j in range(r.randint(4, 6)):
        offset = r.choice((-3, -2, -1, 0, 1, 2, 3))
        # Between adjacent levels the command can flatten or steepen the scale.
        gaps = [1] * (n - 1)
        k = r.randint(2, (n - 1) // 4)
        for pos, i in enumerate(r.sample(range(n - 1), 2*k)):
            gaps[i] = 0 if pos < k else 2
        v = offset
        row = []
        for d in [0] + gaps:
            v += d
            row.append(max(0, min(n-1, v)))
        assert sorted(row) == row
        rows.append(row)
    return rows


def lanes(r):
    # A switchboard routes a simultaneous unordered bundle of k distinct lanes.
    size = r.choice((6, 7))
    k = r.choice((2, 3))
    bundles = list(combinations(range(size), k))
    index = {bundle: i for i, bundle in enumerate(bundles)}
    rows = []
    for j in range(r.randint(4, 6)):
        p = r.sample(range(size), size)
        row = [index[tuple(sorted(p[v] for v in bundle))] for bundle in bundles]
        assert sorted(row) == list(range(len(bundles)))
        rows.append(row)
    return rows


def instance(family, number):
    r = Random(82070013 + family * 100000 + number)
    rows = (calibrate, lanes)[family](r)
    n = len(rows[0])
    symbols = list(range(n))
    goal = symbols[:]
    for _ in range(r.randint(5, 9)):
        row = r.choice(rows)
        goal = [row[i] for i in goal]
    keep = r.sample(symbols, r.randint(max(5, n//4), n-3))
    if number % 5 == 0:
        x, y = keep[:2]
        goal[x], goal[y] = goal[y], goal[x]
    for i in symbols:
        if i not in keep:
            goal[i] = n
    # Neither the original rank of a scale nor the underlying lane sets survive.
    labels = r.sample(symbols, n) + [n]
    def encode(row):
        result = [0]*n
        for i in symbols:
            result[labels[i]] = labels[row[i]]
        return result
    r.shuffle(rows)
    return ' '.join(map(str, [n, len(rows)] + sum(map(encode, rows), []) + encode(goal)))


SERIALS = [
    [1, 2, 4, 6, 7, 11, 14, 16, 17, 18, 19, 23, 24, 26, 27, 28, 29, 32],
    [0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 18, 22],
]
if __name__ == '__main__':
    for family, numbers in enumerate(SERIALS):
        for number in numbers:
            print(instance(family, number))
