"""Reproduce the three-way 0.4.2 match, with no synthetic disk readings."""
from hashlib import sha256
from statistics import geometric_mean, median

from project import aggregate, costs
from v3_report import B, G, T, E, load, rows, timings
from v41_report import local_scores

NAMES = {B: 'Goodboy 0.3', G: '0.4.2', T: 'TAS 7'}


def peak(groups, times):
    # Each group is rounded after taking the median of its per-round
    # geometric means. Then take the rounded mean log across groups.
    axes = [round(median(geometric_mean(r[job]/1e6 for job in g)
                         for r in times), 3) for g in groups]
    return 1000 * costs([axes])[0]


def compare(data, groups):
    assert data['rounds'] == 3 and len(data['runs']) == 9
    assert not data['absent'] and all('error' not in r for r in data['runs'])
    assert all(f['disk'] is None for f in data['fighters'].values())
    local = timings(data, NAMES, groups)
    scores = local_scores(local, True)
    print('Local scores with unmeasured disk', {k:round(v,1) for k,v in scores.items()})
    for key, label in NAMES.items():
        records = rows(data,key)
        times = [{j: r['jobs'][j][0] for j in r['jobs']} for r in records]
        value = peak(groups,times)
        assert abs(value-1000*costs(local[key][:5])[3]) < 1e-6
        print(f'{label}: Peak {value:.2f} us, reduction needed for 1 ms '
              f'{max(0,100*(1-1000/value)):.1f}%')
        for r, sample in zip(records,times,strict=True):
            print(f"  round {r['round']+1}  Peak {peak(groups,[sample]):.2f} us,"
                  f" loop {sum(r['loop'])/1e6:.2f} ms, cold {r['loop'][0]/1e6:.2f} ms,"
                  f" warm median {median(r['loop'][1:])/1e6:.2f} ms,"
                  f" startup {median(x[0] for x in r['startup'])/1e3:.1f} us")
    for n in range(data['rounds']):
        one = dict(data,rounds=1,
                   runs=[dict(r,round=0) for r in data['runs'] if r['round']==n])
        score = local_scores({key:aggregate(one,groups,key) for key in NAMES})
        print(f'Round {n+1} scores', {k:round(v,1) for k,v in score.items()})


def main():
    data, ref = load('v42/contest.json'), load('v3/tas7.json')
    assert sha256((E/'v3/tas7.json').read_bytes()).hexdigest() == (
        '76bf1f3812b1fcfc58cca545ae885cf0ca5a433766c0d0c3086d3eab32b407b6')
    assert data['rules'] == ref['rules'] and data['answers'] == ref['answers']
    assert data['code']['tas'] == ref['code']['tas']
    assert data['fighters'][T]['pins'] == ref['fighters'][T]['pins']
    assert data['code']['goodbase'] == load('v3/v7.json')['code']['goodboy']
    assert data['fighters'][B]['version'] == 'Goodboy 0.3.0'
    assert data['fighters'][G]['version'] == 'Goodboy 0.4.2'
    groups = list(load('field.json')['groups'].values())
    compare(data,groups)
    control = load('v42/exact.json')
    assert control['rules']==data['rules'] and control['answers']==data['answers']
    assert control['code']['goodboy']==data['code']['goodboy']
    assert control['rounds']==1 and len(control['runs'])==1 and not control['absent']
    assert control['fighters'][G]['version']==data['fighters'][G]['version']
    pins = control['fighters'][G]['pins']
    assert set(pins)==set(data['fighters'][G]['pins'])
    assert [k for k,v in pins.items() if data['fighters'][G]['pins'][k]!=v]==['Dockerfile']
    release = E.parent/'fighters/goodboy'
    for name,want in pins.items():
        if name!='commands':
            assert sha256((release/name).read_bytes()).hexdigest()==want,name
    print(f'Published source control run, {len(pins)} pins, '
          f'Peak {1000*costs(aggregate(control,groups,G)[:5])[3]:.2f} us, '
          '480 correct answers. Excluded from the three-way match.')

    if (E/'v42/replay.json').exists():
        print('Complete three-way replay with the public toolchain and final PR pins')
        final=load('v42/replay.json')
        for k in ('rules','answers','code'):
            assert final[k]==data[k],k
        for key in NAMES:
            f=final['fighters'][key]
            assert f['pins']==(pins if key==G else data['fighters'][key]['pins'])
            assert f['version']==data['fighters'][key]['version']
        compare(final,groups)
        for key,label in NAMES.items():
            print(label,'LRU us',*[round(r['jobs']['lru'][0]/1e3,2) for r in rows(final,key)])


if __name__ == '__main__':
    main()
