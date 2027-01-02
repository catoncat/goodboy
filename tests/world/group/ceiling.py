"""Compute post hoc coverage bounds for the local observables in groups.boy."""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
N = 16
BASE = frozenset(range(0, N, 4))
HELD = [frozenset(c) for c in combinations(range(N), 4) if len(BASE.intersection(c)) < 3]


def bits(sources):
    return ''.join(str(int(i in sources)) for i in range(N))


def observations(sources, i):
    # At each distance count distinct sources other than i.
    counts = Counter(min((j - i) % N, (i - j) % N) for j in sources if j != i)
    near = tuple(counts[t] for t in range(1, 4))
    hit = 1 in near
    key = i in sources, min(counts)
    return key, near, hit


def ceiling(classes):
    # A zero-error deterministic classifier can only mark a whole all-dark class.
    return sum(dark for dark, lit in classes.values() if not lit)


def study(folder, compiler):
    assert len(HELD) == 1771
    for name, source in [('pulses', HERE / 'pulses.boy'),
                         ('groups', HERE.parents[2] / 'examples' / 'groups.boy')]:
        subprocess.run([compiler, 'build', folder / name, source], check=True)

    def run(name, arg, text):
        return subprocess.check_output([folder / name, arg], input=text,
                                       text=True).splitlines()

    def record(sources):
        s = bits(sources) + '\n'
        return s + run('pulses', 'xor', s)[0] + '\n'

    opening = record(BASE)
    selected = [r.split() for r in run('groups', 'x', opening + '!!\n') if r.startswith('try ')]
    assert len(selected) == 1
    a, b = map(int, selected[0][2:4])
    assert a in BASE and b not in BASE
    training = opening + record(BASE ^ {a, b})
    assert len(set(HELD)) == len(HELD) and BASE not in HELD and BASE ^ {a, b} not in HELD
    queries = ''.join(bits(s) + '\n?\n' for s in HELD)
    responses = run('groups', 'x', training + queries)
    masks = [r.split()[-1] for r in responses if r.startswith('forecast ')]
    events = run('pulses', 'xor', ''.join(bits(s) + '\n' for s in HELD))
    assert len(masks) == len(events) == len(HELD)

    classes = [defaultdict(lambda: [0, 0]) for _ in range(3)]
    missed = Counter()
    predicted = dark = 0
    for sources, mask, event in zip(HELD, masks, events):
        assert len(mask) == len(event) == N and set(mask + event) <= {'0', '1'}
        for i in range(N):
            key, near, hit = observations(sources, i)
            assert int(event[i]) == hit
            assert not (mask[i] == '1' and hit)
            predicted += mask[i] == '1'
            dark += not hit
            if not hit and mask[i] == '0':
                missed[sum(near)] += 1
            for bins, label in zip(classes, (key, (key, sum(near)), (key, near))):
                bins[label][int(hit)] += 1

    bounds = [ceiling(bins) for bins in classes]
    for sources in (frozenset([0, 1, 4, 6]), frozenset([0, 1, 4, 7])):
        assert sources in HELD
        key, near, hit = observations(sources, 5)
        print('tap 5', sorted(sources), 'signature', key, 'counts', near, 'fires', hit)
    print(f'{len(HELD)} layouts, {N*len(HELD)} taps, {dark} dark, {predicted} identified, no false claims')
    print('post hoc upper bounds (nearest, plus total within 3, plus counts by distance):', bounds)
    print('misses by number of nearby sources:', sorted(missed.items()))
    assert dark == 5384 and predicted == bounds[0] == 3260
    assert bounds[1] < dark and bounds[2] == dark
    assert missed == {2: 2076, 4: 48}


if __name__ == '__main__':
    if not __debug__:
        sys.exit('enable assertions')
    driver = Path(sys.argv[1] if len(sys.argv) > 1 else 'build/goodboy').resolve()
    with tempfile.TemporaryDirectory() as tmp:
        study(Path(tmp), driver)
