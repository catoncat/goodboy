"""Replay the private Linux rehearsal, plus a separate historical projection."""
from hashlib import sha256
from itertools import permutations
from math import hypot
from statistics import fmean, geometric_mean, median

from ladder import ladder, roster
from project import aggregate, costs
from v3_report import B, E, G, T, load, rows, timings
from v4_report import scenario


def local_scores(parts, verbose=False):
    """Use the neutral 50 for the upstream native run's unmeasured disk."""
    readings = {key: costs(row[:5]) for key, row in parts.items()}
    usual = {i: round(fmean(row[i] for row in readings.values()), 3)
             for i in (1, 3, 4)}
    pair = {}
    for a, b in permutations(readings, 2):
        values, weights = [], []
        for i, (x, y) in enumerate(zip(readings[a], readings[b], strict=True)):
            values.append(100 / (1 + x / y))
            weights.append(hypot(1, max(x, y)/usual[i]) if i in usual else 1)
        pair[a, b] = fmean([*values, 50], weights=[*weights, 1])
        if a == G and verbose:
            print(f'{a} vs {b}, axis points', *(f'{x:.2f}' for x in values), '50.00',
                  f'weighted {pair[a,b]:.3f}')
    return {a: fmean(pair[a,b] for b in readings if b != a) for a in readings}


def sensitivity(local):
    """Counterfactuals only. Keep the contest report and all original readings."""
    from copy import deepcopy
    observed = load('v41/loops41.json')
    adjusted = deepcopy(local)
    for key in (G,B):
        loops = observed[key.split('-')[0]]
        adjusted[key][1] = [round(median(sum(t['ns'] for t in r)/1e6 for r in loops),3)]
    scores = local_scores(adjusted)
    print('Hypothetical only, replace just the two dev medians with nine new readings')
    print('Dev in ms', adjusted[B][1][0], adjusted[G][1][0])
    print('Scores', {k:round(v,3) for k,v in scores.items()})
    for axis, label in ((1,'dev (ms)'), (3,'Peak (us)'), (0,'all three source metrics (%)')):
        lo, hi = .01, 2
        alt = deepcopy(adjusted)
        for _ in range(30):
            mid = (lo+hi)/2
            alt[G][axis] = [v*mid for v in adjusted[G][axis]]
            trial = local_scores(alt)
            if trial[G] > trial[B]:
                lo = mid
            else:
                hi = mid
        scale = {1:1,3:1000,0:100/costs(adjusted[G][:5])[0]}[axis]
        print('Break-even by changing only',label,round(lo*costs(adjusted[G][:5])[axis]*scale,3))
    print()


def main():
    contest, source, ref = (load(name) for name in
                            ('v41/contest.json', 'field.json', 'v3/tas7.json'))
    assert sha256((E/'v3/tas7.json').read_bytes()).hexdigest() == (
        '76bf1f3812b1fcfc58cca545ae885cf0ca5a433766c0d0c3086d3eab32b407b6')
    assert contest['rounds'] == 3 and len(contest['runs']) == 9
    assert not contest['absent'] and all('error' not in r for r in contest['runs'])
    assert contest['rules'] == ref['rules'] and contest['answers'] == ref['answers']
    assert contest['code']['tas'] == ref['code']['tas']
    assert contest['fighters'][T]['pins'] == ref['fighters'][T]['pins']
    assert contest['code']['goodbase'] == load('v3/v7.json')['code']['goodboy']
    assert contest['fighters'][B]['version'] == 'Goodboy 0.3.0'
    assert contest['fighters'][G]['version'] == 'Goodboy 0.4.1-dev'
    assert all(r['disk'] is None for r in contest['fighters'].values())
    groups = list(source['groups'].values())
    names = {B: 'Goodboy 0.3', G: '0.4.1-dev', T: 'TAS 7'}
    local = timings(contest, names, groups)
    print('Native contest, disk unmeasured')
    scores = local_scores(local, True)
    print('Recomputed scores', {k: round(v, 1) for k,v in scores.items()})
    for key, label in names.items():
        print(label)
        for row in rows(contest,key):
            print(f"  round {row['round']+1}   job geomean "
                  f"{geometric_mean(x[0] for x in row['jobs'].values())/1e3:.1f} us, "
                  f"loop {sum(row['loop'])/1e6:.2f} ms, clean {row['loop'][0]/1e6:.2f} ms, "
                  f"warm median {median(row['loop'][1:])/1e6:.2f} ms, "
                  f"startup {median(a[0] for a in row['startup'])/1e3:.1f} us")
    for n in range(3):
        each = dict(contest, rounds=1,
                    runs=[dict(r,round=0) for r in contest['runs'] if r['round']==n])
        score = local_scores({key: aggregate(each,groups,key) for key in names})
        print(f'round {n+1} scores', {k:round(v,1) for k,v in score.items()})
    print()
    sensitivity(local)
    field = roster(source)
    ranks, _ = ladder(field)
    assert [(key, skin, round(score,1)) for key,(_,score,skin) in ranks.items()] == [
        (r['id'],r['skin'],r['score']) for r in source['ladder']]
    sizes = load('v41/sizes.json')
    for key in (B, G):
        scenario(names[key], key, local, field, aggregate(ref, groups, T), sizes)


if __name__ == '__main__':
    main()
