"""Summarize the local three-way run. The six-axis scenarios are estimates."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from statistics import geometric_mean, median
from ladder import ladder, roster
from project import aggregate, costs, MIB
from v3_report import B, G, T, load, rows, timings

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT/'evidence/v4'


def scenario(label, key, local, field, reference, sizes):
    # Anchor each job group and each other submetric separately, to the
    # single TAS PR run. Each version enters a separate hypothetical field.
    relative = [local[key][0]]
    for axis in (1, 2, 3, 4):
        relative.append([max(1 if axis == 4 else 0, ref*gb/tas)
                         for ref, gb, tas in zip(reference[axis], local[key][axis],
                                                local[T][axis], strict=True)])
    relative.append([ref + (n-m)/MIB for ref, n, m in
                     zip(reference[5], sizes[key], sizes[T], strict=True)])
    opponents = {**field, 'tas': {T: costs(reference)}}
    print(f'{label} single-PR anchor, hypothetical scores only')
    print('Axes: source, dev, start, peak, memory, disk')
    print('Goodboy', *(f'{x:.4f}' for x in costs(relative)))
    print('TAS    ', *(f'{x:.4f}' for x in costs(reference)))
    print('Scenario                   place  Goodboy      TAS      gap')
    def evaluate(tag, parts):
        result, _ = ladder({**opponents, 'goodboy': {G: costs(parts)}})
        rank, score, _ = result['goodboy']
        rival = result['tas'][1]
        print(f'{tag:26} {rank:5d} {score:8.3f} {rival:8.3f} {score-rival:+8.3f}')
    evaluate('local ratios', relative)
    for factor in (1.1, 1.25, 1.5, 2.0):
        slow = deepcopy(relative)
        for i in [1, 2, 3]:
            for j in range(len(slow[i])):
                if i != 2 or j == 0:
                    slow[i][j] *= factor
        evaluate(f'Goodboy time x{factor:.2f}', slow)
    print()


def main():
    contest = load('v4/contest.json')
    source = load('field.json')
    ref = load('v3/tas7.json')
    assert sha256((FOLDER.parent/'v3/tas7.json').read_bytes()).hexdigest() == (
        '76bf1f3812b1fcfc58cca545ae885cf0ca5a433766c0d0c3086d3eab32b407b6')
    assert contest['rounds'] == 3 and len(contest['runs']) == 9
    assert all('error' not in row for row in contest['runs'])
    assert contest['rules'] == ref['rules'] and contest['answers'] == ref['answers']
    assert contest['code']['tas'] == ref['code']['tas']
    assert contest['fighters'][T]['pins'] == ref['fighters'][T]['pins']
    assert contest['code']['goodbase'] == load('v3/v7.json')['code']['goodboy']
    assert contest['fighters'][B]['version'] == 'Goodboy 0.3.0'
    assert contest['fighters'][G]['version'] == 'Goodboy 0.4.0-dev'
    groups = list(source['groups'].values())
    names = {B: 'Goodboy 0.3', G: 'Goodboy 0.4', T: 'TAS 7'}
    local = timings(contest, names, groups)
    for key, label in names.items():
        print(label)
        for row in rows(contest,key):
            jobs = row['jobs']
            print(f"  round {row['round']+1}: {geometric_mean(x[0] for x in jobs.values())/1e3:.1f} us, "
                  f"11 loops {sum(row['loop'])/1e6:.1f} ms, "
                  f"startup {median(a[0] for a in row['startup'])/1e3:.1f} us")
    print()
    field = roster(source)
    ranks, _ = ladder(field)
    assert [(key, skin, round(score,1)) for key,(_,score,skin) in ranks.items()] == [
        (r['id'],r['skin'],r['score']) for r in source['ladder']]
    if (FOLDER/'sizes.json').exists():
        sizes = load('v4/sizes.json')
        for key in (B, G):
            scenario(names[key], key, local, field, aggregate(ref, groups, T), sizes)


if __name__=='__main__':
    main()
