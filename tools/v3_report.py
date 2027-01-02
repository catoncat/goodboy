"""Reproduce 0.3 timings and explicitly hypothetical six-axis projections."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from statistics import geometric_mean, median

from ladder import ladder, roster
from project import aggregate, costs, MIB

E = Path(__file__).resolve().parents[1]/'evidence'
G, B, T, S = 'goodboy-native', 'goodbase-native', 'tas-tas', 'tasnext-tas'


def load(name):
    return json.loads((E/name).read_bytes())


def rows(data, key):
    return sorted((r for r in data['runs'] if r['fighter']==key),key=lambda r:r['round'])


def timings(data, names, groups):
    ordered = {k:rows(data,k) for k in names}
    assert not data['absent'] and len(ordered)==len(data['fighters'])
    assert all(len(r)==data['rounds'] for r in ordered.values())
    assert sum(len(v) for v in data['answers'].values()) == 480
    jobs = [j for group in groups for j in group]
    print(f"Debian arm64, {data['rounds']} local rounds. Times below in microseconds.")
    print(f"{'workload':16s}",*(f'{n:>11}' for n in names.values()))
    values={k:{} for k in names}
    for j in jobs:
        for k in names:
            values[k][j]=median(r['jobs'][j][0] for r in ordered[k])/1000
        print(f'{j:16s}',*(f'{values[k][j]:11.2f}' for k in names))
    def line(label, fn):
        print(f'{label:16s}', *(f'{fn(k):11.2f}' for k in names))
    line('job geomean',lambda k:geometric_mean(values[k].values()))
    line('without life',lambda k:geometric_mean(t for j,t in values[k].items() if j!='life'))
    print(f"{'under 1 ms':16s}", *(f"{sum(t<1000 for t in values[k].values()):11d}" for k in names))
    # The official aggregation takes the median of per-round group means.
    parts={k:aggregate(data,groups,k) for k in names}
    line('Peak, grouped',lambda k:costs(parts[k][:5])[3]*1000)
    line('11 builds (ms)',lambda k:parts[k][1][0])
    line('startup (us)',lambda k:parts[k][2][0]*1000)
    line('startup MiB',lambda k:parts[k][2][1])
    line('tokens',lambda k:parts[k][0][0])
    line('change tokens',lambda k:parts[k][0][2])
    for k in names:
        if k==G:
            continue
        slower = [j for j in jobs if values[k][j]<values[G][j]]
        ratios=[geometric_mean(values[k][j]/values[G][j] for j in jobs if j!=omit)
                for omit in (None,'life')]
        p=costs(parts[k][:5])[3]/costs(parts[G][:5])[3]
        perround=[geometric_mean(right['jobs'][j][0]/left['jobs'][j][0] for j in jobs)
                  for left,right in zip(ordered[G],ordered[k],strict=True)]
        won=sum(values[k][j]>values[G][j] for j in jobs)
        print(f"vs {names[k]}: {won}/20 faster, Peak {p:.3f}x, by job {ratios[0]:.3f}x,"
              f" no life {ratios[1]:.3f}x, individual rounds",*(f"{r:.3f}x" for r in perround))
        print("  slower:",', '.join(slower) or 'none')
    print()
    return parts


def separate_rounds(data, groups):
    if len(data['fighters'])==4:
        print("The third four-way round overlapped kit compression.")
    print("Peak in microseconds, with each round aggregated separately.")
    keys=list(data['fighters'])
    print(f"{'round':15s}",*(f"{k:>17s}" for k in keys))
    for n in range(data['rounds']):
        runs=[dict(r,round=0) for r in data['runs'] if r['round']==n]
        one=dict(data,rounds=1,runs=runs)
        print(f"{n+1:15d}",*(f"{1000*costs(aggregate(one,groups,k)[:5])[3]:17.2f}" for k in keys))
    print()


def paired_checks():
    data=load('v3/recheck.json')
    results=data['results']
    assert set(results)=={'finalapp','v02','tas5','tas7'}
    group=[k for k in results['finalapp'] if k!='start']
    assert len(group)==20
    def time(name,job):
        runs=results[name][job]
        assert len(runs)==data['rounds'] and min(r['count'] for r in runs)>=24
        return median(r['ns'] for r in runs)/1000
    print(f"Alternating release binaries, {data['rounds']} rounds x {data['seconds']} s per job.")
    for name in results:
        ratio={j:time(name,j)/time('finalapp',j) for j in group}
        print(f"{name:10s} {geometric_mean(time(name,j) for j in group):8.2f} us by job, "
              f"{sum(r>1 for r in ratio.values()):2d}/20 slower than 0.3, "
              f"{geometric_mean(ratio.values()):.3f}x, "
              f"without life {geometric_mean(r for j,r in ratio.items() if j!='life'):.3f}x")
    print("Compiler transformations enabled separately and together, sort only.")
    ablation=load('v3/ablation.json')
    for name,measures in ablation['results'].items():
        times=[r['ns']/1000 for r in measures['sort']]
        assert len(times)==ablation['rounds']
        print(f"{name:10s} {median(times):8.2f} us, range {min(times):.2f}..{max(times):.2f}")
    print()
    extra=load('v3/cache4-all.json')
    print('Separate LRU experiment. Full binaries, short runs, excluded from projections.')
    for name,items in extra['results'].items():
        assert sorted(items)==sorted([*group,'start'])
        assert all(len(items[j])==extra['rounds'] and min(r['count'] for r in items[j])>=24 for j in group)
        t={j:median(r['ns'] for r in items[j])/1000 for j in group}
        print(f"{name:10s} LRU {t['lru']:8.2f} us, geometric mean {geometric_mean(t.values()):8.2f} us")
    print()


def estimate(label, field, local, key, reference, disk, disk_tag):
    """Anchor each measured group to its counterpart from the same TAS version."""
    projected=[local[G][0]]
    for axis in (1,2,3,4):
        projected.append([max(1 if axis==4 else 0,r*x/y)
                          for r,x,y in zip(reference[axis],local[G][axis],local[key][axis],strict=True)])
    projected.append([p+(disk['gb',k]-disk[disk_tag,k])/MIB
                      for p,k in zip(reference[5],('app','dev'),strict=True)])
    opponents={**field,'tas':{T:costs(reference)}}

    def compare(parts):
        target=costs(parts)
        ranks, duel=ladder({**opponents,'goodboy':{G:target}})
        rank,g,_=ranks['goodboy']
        t=ranks['tas'][1]
        return rank,g,t,g-t,duel(target,opponents['tas'][T]),next(k for k in ranks if k!='goodboy')

    def show(label,parts):
        rank,g,t,gap,p,other=compare(parts)
        print(f'{label:26} #{rank}  {g:7.3f}  {t:7.3f}  {gap:+7.3f}  {p:7.3f}  {other}')

    print(label)
    print('  Six projected costs (expression, dev, start, Peak, memory, disk)')
    for name, value in (('Goodboy',projected),('TAS',reference)):
        print(f'  {name:8}',*(f'{x:.4f}' for x in costs(value)))
    print('Scenario                   rank  Goodboy      TAS      gap     duel  best other')
    show('Local ratios',projected)
    parity=deepcopy(projected)
    parity[2]=reference[2]
    show('Equal startup and RSS',parity)
    parity[3]=reference[3]
    show('Also equal Peak times',parity)
    stress=deepcopy(projected)
    stress[2]=[2*reference[2][0],reference[2][1]]
    stress[3]=reference[3]
    show('2x startup, equal Peak',stress)
    for scale in (1.15, 1.30, 1.50):
        slower=deepcopy(projected)
        for a in (1,2,3):
            for j in range(len(slower[a])):
                if a!=2 or j==0: slower[a][j]*=scale
        show(f'Goodboy times x{scale:.2f}',slower)
    print()


def main():
    field=load('field.json')
    groups=list(field['groups'].values())
    official=load('v3/tas7.json')
    assert sha256((E/'v3/tas7.json').read_bytes()).hexdigest()=='76bf1f3812b1fcfc58cca545ae885cf0ca5a433766c0d0c3086d3eab32b407b6'
    local=load('v3/four.json')
    latest=load('v3/v7.json')
    for data in (local,latest):
        assert data['rules']==official['rules'] and data['answers']==official['answers']
    assert latest['fighters'][T]['pins']==official['fighters'][T]['pins']
    assert latest['code']['tas']==official['code']['tas']
    assert local['code']['goodboy']==latest['code']['goodboy']
    assert local['fighters'][G]['pins']==latest['fighters'][G]['pins']
    common=roster(field)
    before,_=ladder(common)
    assert [(k,s,round(n,1)) for k,(_,n,s) in before.items()]==[
        (r['id'],r['skin'],r['score']) for r in field['ladder']]
    v5,=(s['parts'] for f in field['fighters'] for s in f['skins'] if s['id']==T)
    v6=load('tas6-summary.json')['parts']
    v7=aggregate(official,groups,T)
    disk={}
    for line in (E/'v3/disk.log').read_text().splitlines():
        cells=line.split()
        if len(cells)==3 and cells[1] in ('app','dev'):
            disk[cells[0],cells[1]]=int(cells[2])
    old=timings(local,{G:'Goodboy 0.3',B:'Goodboy 0.2',T:'TAS 5',S:'TAS 6'},groups)
    separate_rounds(local,groups)
    new=timings(latest,{G:'Goodboy 0.3',T:'TAS 7'},groups)
    separate_rounds(latest,groups)
    print('Offline projections only. 33 incumbents, one TAS version at a time.')
    print('Local time ratios projected onto TAS official readings. Disk uses file-size deltas.')
    print('v5 has 15 official rounds. v6 and v7 each have a single PR round.\n')
    estimate('TAS 5 (leaderboard)',common,old,T,v5,disk,'tas5')
    first_two=dict(local,rounds=2,runs=[r for r in local['runs'] if r['round']<2])
    clean={k:aggregate(first_two,groups,k) for k in [G,T]}
    estimate('TAS 5 (first two rounds only)',common,clean,T,v5,disk,'tas5')
    estimate('TAS 6 (previous PR)',common,old,S,v6,disk,'tas6')
    estimate('TAS 7 (current PR)',common,new,T,v7,disk,'tas7')
    paired_checks()


if __name__=='__main__':
    main()
