"""Local, deterministic, standard-library verification. Prints aggregate results only."""
import ast
import hashlib
import operator
import random
import re
import resource
import sys
import time
from collections import Counter
from pathlib import Path

from bank import problems

ROOT = Path(__file__).resolve().parent
OPS = {'+': operator.add, '-': operator.sub, '*': operator.mul,
       'a': abs, 'm': max, 'n': min}
GRID = [(x, y) for x in range(-28, 29) for y in range(-28, 29)]
SMALL = [(x, y) for x in range(-4, 5) for y in range(-4, 5)]
INDEX = [(x + 28) * 57 + y + 28 for x, y in SMALL]
LEAVES = {k: [point[i] for point in GRID] for i, k in enumerate('xy')}
LEAVES.update({str(k): [k] * len(GRID) for k in (0, 1)})


def expand(expr):
    assert 0 < len(expr) <= 75 and set(expr) <= set('xy01+-*mna')
    stack = []
    peak = 0
    for token in reversed(expr):
        if token in LEAVES:
            values = LEAVES[token]
        else:
            args = [stack.pop() for _ in range(1 if token == 'a' else 2)]
            values = list(map(OPS[token], *args))
        peak = max(peak, max(values), -min(values))
        assert peak < 10**9
        stack.append(values)
    assert len(stack) == 1
    return tuple(stack[0]), peak


def read_definition(node, x, y):
    if isinstance(node, ast.BinOp):
        op = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}[type(node.op)]
        return op(read_definition(node.left, x, y), read_definition(node.right, x, y))
    if isinstance(node, ast.Call):
        op = {'M': max, 'N': min, 'A': abs}[node.func.id]
        return op(*(read_definition(arg, x, y) for arg in node.args))
    if isinstance(node, ast.Name):
        return {'x': x, 'y': y}[node.id]
    assert isinstance(node, ast.Constant) and node.value in (0, 1)
    return node.value


def main():
    assert __debug__, 'Run without -O'
    start = time.process_time()
    rows = iter(line.split('|') for line in (ROOT / 'README.md').read_text(encoding='utf-8').splitlines()
                if re.match(r'^\| [0-9]+ \|', line))
    print('bank.py SHA-256', hashlib.sha256((ROOT / 'bank.py').read_bytes()).hexdigest())
    seen = set()
    samples = []
    for split in (1, 2):
        items = problems(split, 0)
        assert type(items) == list and len(items) >= 30
        other = problems(split, 2**32 - 1)
        assert items == other and other is not items
        counts, lengths, peaks, modes = [], [], [], []
        for i, item in enumerate(items, 1):
            assert isinstance(item, tuple) and len(item) == 2
            cat, expr = item
            assert re.fullmatch('[a-zA-Z_]+', cat)
            nops = sum(c in OPS for c in expr)
            assert 3 <= nops <= 9, (split, i, nops)
            counts.append(nops)
            lengths.append(len(expr))
            full, peak = expand(expr)
            peaks.append(peak)
            assert full not in seen, (split, i, 'duplicate')
            seen.add(full)
            small = tuple(full[k] for k in INDEX)
            row = next(rows)
            assert int(row[1]) == i and row[2].strip() == cat
            tree = ast.parse(row[5].strip().strip('`'), mode='eval').body
            assert small == tuple(read_definition(tree, x, y) for x, y in SMALL)
            assert any(small[k] != small[k+9] for k in range(72))
            assert any(small[k] != small[k+1] for k in range(80) if k % 9 != 8)
            mode = max(Counter(small).values()) / len(small)
            assert mode < .4, (split, i, mode)
            modes.append(mode)
            samples.append(small)
        heavy = sum(k >= 5 for k in counts)
        assert 2 * heavy >= len(items)
        print(f'Form {split}: {len(items)} items, {len(set(c for c, _ in items))} categories, '
              f'ops {min(counts)}..{max(counts)}, 5..9 ops {heavy}, max length {max(lengths)}, '
              f'peak absolute intermediate {max(peaks)}, highest small-grid mode {max(modes):.2%}')
    assert next(rows, None) is None
    print('Distinct complete tables:', len(seen), 'points per table:', len(GRID))
    for seed, trials in ((1781, 64), (94213, 256)):
        rng = random.Random(seed)
        distinct = []
        for _ in range(trials):
            idx = rng.sample(range(len(SMALL)), 12)
            distinct.append(len({tuple(v[k] for k in idx) for v in samples}))
        print(f'Seed {seed}: 12-point trials with all items distinct:', distinct.count(len(seen)),
              '/', trials, 'minimum distinct:', min(distinct))
    print('PASS: interface, syntax, limits, full-domain uniqueness, definitions, both inputs, small-grid mode')
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print('Python', sys.version.split()[0], 'CPU seconds %.3f' % (time.process_time()-start),
          'peak RSS MiB %.2f' % (rss / (1024**2 if sys.platform == 'darwin' else 1024)))


if __name__ == '__main__':
    main()
