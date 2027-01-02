"""Reconstruct two recorded searches from grid geometry. No solver imports."""
import csv
import random
import sys
from collections import deque
from pathlib import Path

DIRECTIONS = {'a': (0, -1), 'b': (0, 1), 'c': (1, 0)}


def load(root):
    tasks = {}
    for part in (1, 2):
        lines = iter((root / f'tests/transfer43/google/{part}.in').read_text().splitlines())
        for index in range(1, int(next(lines))+1):
            height, width = map(int, next(lines).split())
            cells = {(r, c): tile for r in range(1, height+1)
                     for c, tile in enumerate(next(lines), 1) if tile != '#'}
            if 2 <= len(cells) <= 64:
                for name in sorted(x for x in cells.values() if x.isdigit()):
                    goal, = (pos for pos, v in cells.items() if v == name)
                    tasks[f'{part}.{index}.{name}'] = cells, goal
    return tasks


def transitions(cells):
    def move(p, delta):
        dest = (p[0]+delta[0], p[1]+delta[1])
        return dest if dest in cells else p
    return {p: {k: move(p, delta) for k, delta in DIRECTIONS.items()} for p in cells}


def challenge(cells, target, labels, trained, cap, log):
    step = transitions(cells)
    starts = {target}
    todo = [target]
    while todo:
        y, x = todo.pop()
        for p in ((y, x-1), (y, x+1), (y-1, x)):
            if p in cells and p not in starts:
                starts.add(p)
                todo.append(p)
    def blocks(p):
        return sum(x == p for x in step[p].values())
    def priority(p):
        return (-blocks(p), -len(set(step[p].values())), labels[p]) if trained else (labels[p],)
    order = sorted(starts, key=priority)
    scans = 3 * len(cells) if trained else 0
    reads = scans
    attempts = 0
    required = []
    log(f'  Task {"trained" if trained else "cold"}, budget {cap}, starts {len(starts)}, '
        f'first checked {order[0]}, feature reads {reads}')

    def shortest():
        nonlocal attempts, reads
        seed = tuple(required)
        visited = {seed}
        queue = deque([(seed, '')])
        while queue:
            state, prefix = queue.popleft()
            if len(prefix) == 16:
                return '?'
            for ch in DIRECTIONS:
                attempts += 1
                if reads + len(state) > cap:
                    return '?'
                reads += len(state)
                nxt = tuple(step[p][ch] for p in state)
                if nxt in visited:
                    continue
                visited.add(nxt)
                if all(p == target for p in nxt):
                    return prefix + ch
                if len(visited) >= 60_000:
                    return '?'
                queue.append((nxt, prefix+ch))
        return '-'

    word = ''
    while True:
        for p in order:
            pos = p
            for ch in word:
                if reads == cap:
                    return '?', reads, attempts, len(required)
                reads += 1
                pos = step[pos][ch]
            if pos != target:
                log(f'    {word or "_"} fails from {p} (blocked {blocks(p)}), ends at {pos}')
                assert p not in required
                required.append(p)
                break
        else:
            log(f'    {word or "_"} passes all {len(order)} starts at {target}')
            if len(required) == 1:
                pos = required[0]
                path = [pos]
                for ch in word:
                    pos = step[pos][ch]
                    path.append(pos)
                log(f'    Single-witness path {path}')
                log(f'    Reads = {scans} observation + {attempts} single-state search'
                    f' + {len(order)} x {len(word)} final replay = {reads}')
            break
        word = shortest()
        if word in ('?', '-'):
            log(f'    {word} searching with {len(required)} witnesses')
            break
    return word or '_', reads, attempts, len(required)


def main(root, out):
    if not __debug__:
        raise RuntimeError('requires Python assertions')
    tasks = load(root)
    with (root / 'evidence/transfer43/predictions.csv').open() as handle:
        records = {(int(r['rename']), r['case'], int(r['budget']), int(r['learned'])):
                   (r['word'], int(r['reads']), int(r['trials']), int(r['rounds']))
                   for r in csv.DictReader(handle)}
    # First loss in label shuffle 9, in the same order as the original test.
    lost = next(k for k in tasks if records[9, k, 50_000, 0][0] != '?'
                and records[9, k, 50_000, 100][0] == '?')
    rng = random.Random(17071833)
    for _ in range(9):
        perm = {k: dict(zip(g, rng.sample(range(len(g)), len(g)))) for k, (g, _) in tasks.items()}
    lines = ['Independent reconstruction. Coordinates (row, column), 1-based including the border.',
             'a left, b right, c down. _ empty, ? unknown, - no solution.']
    for copy, key, budgets in ((0, '1.9.3', (50_000, 2_000_000)), (9, lost, (50_000,))):
        cells, target = tasks[key]
        labels = dict(zip(cells, range(len(cells)))) if copy == 0 else perm[key]
        lines.append(f'\nCase {key}, renaming {copy}, target {target}, {len(cells)} cells')
        for budget in budgets:
            for trained in (0,100):
                result = challenge(cells, target, labels, trained, budget, lines.append)
                assert result == records[copy,key,budget,trained], (key, budget, trained, result)
                lines.append(f'    Verified against predictions.csv (word, reads, attempts, searches) {result}')
    out.mkdir(exist_ok=True, parents=True)
    text = '\n'.join(lines) + '\n'
    (out/'trace.txt').write_text(text)
    print(text, end='')


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
