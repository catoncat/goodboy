"""Independent shortest-path and legality check for the silent gantry."""
from collections import deque
from functools import lru_cache
from itertools import product
from pathlib import Path
import subprocess
import sys

NAMES = ('east', 'south', 'west', 'north')
DELTAS = ((1, 0), (0, 1), (-1, 0), (0, -1))
ROOT = Path(__file__).resolve().parent


def step(n, points, a):
    dx, dy = DELTAS[a]
    def rail(v):
        return min(max(0, v), n - 1)
    after = frozenset((rail(x + dx), rail(y + dy)) for x, y in points)
    return None if after & {(1, n // 2), (n // 2, 2)} else after


@lru_cache(None)
def solve(n, order):
    start = frozenset((x, y) for x, y in product(range(n), repeat=2) if min(x, y) == 0)
    goal = {(n - 2, n - 2)}
    queue = deque([(start, ())])
    seen = {start}
    while queue:
        points, path = queue.popleft()
        if points == goal:
            return path
        for a in map(int, order):
            child = step(n, points, a)
            if child and child not in seen:
                seen.add(child)
                queue.append((child, path + (a,)))
    raise ValueError(n)


def main():
    rows = []
    for n in range(5, 9):
        for order in ('0123', '3210'):
            path = solve(n, order)
            print(n, order, len(path), ''.join(NAMES[a][0] for a in path))
            for ticks in (len(path) - 1, len(path)):
                row = [str(n), str(ticks), order]
                rows.append('\t'.join(row))
                if len(sys.argv) > 1:
                    p = subprocess.run([sys.argv[1], *row], capture_output=True, text=True, timeout=15)
                    if ticks < len(path):
                        if (p.returncode, p.stdout) != (3, ''):
                            raise AssertionError((row, p.returncode, p.stdout[:200]))
                    else:
                        commands = [line.strip() for line in p.stdout.splitlines() if 'print(' in line]
                        expected = [f'print("do {NAMES[a]}");' for a in path] + ['print("done");']
                        if p.returncode != 0 or commands != expected or 'Worst observations 0,' not in p.stdout:
                            raise AssertionError((row, p.returncode, commands, expected))
    data = '\n'.join(rows) + '\n'
    if data != (ROOT/'cases.tsv').read_text():
        raise AssertionError('the fixture differs from the paired design')


if __name__ == '__main__':
    main()
