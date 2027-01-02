"""Exhaustive range check, semantic separation and interface regression tests."""
import operator
import random
import re
from collections import Counter
from bank import problems

OPS = {'+': operator.add, '-': operator.sub, '*': operator.mul, 'm': max, 'n': min}
DOMAIN = list(range(-28, 29))
GRID = [(x, y) for x in DOMAIN for y in DOMAIN]
LEAVES = {k: [point[i] for point in GRID] for i, k in enumerate('xy')}
LEAVES.update({k: [int(k)] * len(GRID) for k in '01'})
SMALL = [i for i, (x, y) in enumerate(GRID) if max(abs(x), abs(y)) <= 4]
TEST = [(-4,-2), (-4,3), (-2,1), (-1,-3), (0,0), (0,4),
        (1,-4), (1,2), (2,0), (3,-1), (3,4), (4,2)]
PROBES = [GRID.index(pair) for pair in TEST]


def evaluate(expr):
    assert 0 < len(expr) <= 75
    stack, count, peak = [], 0, 28
    for token in reversed(expr):
        if token in LEAVES:
            stack.append(LEAVES[token])
            continue
        count += 1
        if token == 'a':
            assert stack
            values = list(map(abs, stack.pop()))
        else:
            assert token in OPS and len(stack) >= 2
            lhs, rhs = stack.pop(), stack.pop()
            values = list(map(OPS[token], lhs, rhs))
        peak = max(peak, max(values), -min(values))
        assert peak < 10**9
        stack.append(values)
    assert len(stack) == 1 and 3 <= count <= 9
    return stack[0], count, peak


def main():
    assert __debug__, 'Run without -O'
    before = random.getstate()
    seen, probes, transforms = set(), set(), set()
    for split in (1, 2):
        data = problems(split, 0)
        assert type(data) is list and len(data) >= 70
        for seed in (0, 1, 127, 123456789, 2**32 - 1):
            other = problems(split, seed)
            assert other == problems(split, seed) and other is not data
            assert other[0] == data[0] and sorted(other) == sorted(data)
            if seed:
                assert other[1:] != data[1:]
            other.clear()
            assert problems(split, 0) == data
        counts, lengths, peaks, modes, variety = Counter(), [], [], [], []
        for index, row in enumerate(data):
            assert type(row) is tuple and len(row) == 2
            category, expr = row
            assert re.fullmatch('[A-Za-z_]+', category)
            values, count, peak = evaluate(expr)
            if index == 0:
                assert 5 <= count <= 7
            counts[count] += 1
            lengths.append(len(expr))
            peaks.append(peak)
            sample = tuple(values[i] for i in SMALL)
            probe = tuple(values[i] for i in PROBES)
            assert sample not in seen, (split, index, 'duplicate')
            assert probe not in probes, (split, index, 'probe collision')
            seen.add(sample)
            probes.add(probe)
            assert sample not in transforms, (split, index, 'swap or negative')
            swapped = tuple(sample[i*9+j] for j in range(9) for i in range(9))
            for variant in (sample, swapped):
                transforms.update((variant, tuple(-v for v in variant)))
            freq = Counter(sample)
            modes.append(max(freq.values()))
            variety.append(len(freq))
            assert len(set(sample[i:i+9] for i in range(0,81,9))) >= 4
            assert len(set(sample[i::9] for i in range(9))) >= 4
        assert max(modes) <= 32 and min(variety) >= 7
        heavy = sum(n for k, n in counts.items() if k >= 5)
        assert 2 * heavy >= len(data)
        print(f'Split {split} | items {len(data)} | categories {len(set(c for c, _ in data))}')
        print('Operations', dict(sorted(counts.items())), '| 5-9 operations', heavy)
        print('Maximum length', max(lengths), '| maximum absolute intermediate', max(peaks))
        print('Small grid | min distinct', min(variety), '| max mode', max(modes), 'of 81')
    assert random.getstate() == before
    print('Distinct signatures across splits | 9x9', len(seen), '| 12 probes', len(probes))
    print('PASS | exhaustive 57x57 intermediate bounds, syntax, diversity, seed and API checks')


if __name__ == '__main__':
    main()
