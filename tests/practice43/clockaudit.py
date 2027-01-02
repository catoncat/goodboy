"""Recompute balanced rotation timings. Positive percentages mean less time."""
if not __debug__:
    raise RuntimeError('run without Python -O')

import argparse
import csv
from pathlib import Path
from statistics import median

COURSE = 'course93'
BASES = ('fixed15', 'fixed21', 'shuffled93')
TIMES = ('wall', 'cpu', 'first', 'exit')


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def audit(folder):
    raw = read(folder/'clocked.tsv')
    tables = read(folder/'timing.tsv')
    data = {((r['family'], int(r['index'])), int(r['round']), r['method']):r for r in raw}
    keys = sorted({k for k,_,_ in data})
    families = sorted({f for f,_ in keys})
    methods = sorted({m for _,_,m in data})
    rounds = sorted({n for _,n,_ in data})
    assert len(raw) == len(data) == len(keys)*len(methods)*len(rounds) > 0
    assert set((COURSE,*BASES)) <= set(methods)
    slots = list(range(1,len(methods)+1))
    for k in keys:
        assert len({data[k,n,m]['exit'] for n in rounds for m in methods}) == 1
        for n in rounds:
            assert sorted(int(data[k,n,m]['slot']) for m in methods) == slots
        for m in methods:
            assert sorted(int(data[k,n,m]['slot']) for n in rounds) == sorted(
                slots*(len(rounds)//len(methods)))

    # Audit all published aggregate cells, including metrics outside the comparison.
    assert len(tables) == len({(r['family'],r['method']) for r in tables}) == (len(families)+1)*len(methods)
    for row in tables:
        name,m = row['family'],row['method']
        assert name in families+['all'] and m in methods
        for t in TIMES:
            samples = sorted(int(data[k,n,m][t+'_ns'])/1e6 for k in keys
                             if name in ('all',k[0]) for n in rounds)
            assert len(samples) == int(row['samples'])
            values = median(samples),samples[(9*len(samples)-1)//10],sum(samples)
            for stat,value in zip(('median','p90','total'),values):
                field = f'{t}_{stat}_ms'
                assert abs(value-float(row[field])) <= 0.0000051, (name,m,field,value)
    print(f'Checked {len(keys)} inputs, {len(methods)} methods, {len(rounds)} rounds, '
          f'{len(raw)} launches. Slots balanced, exit codes and time aggregates matched.')
    print('Savings (%) = 100 * (1 - course93 / baseline). Positive is faster.')
    print('wall ends at the first ask/done or silent exit. CPU and exit cover the whole child.')
    print('Case medians: take the median over rounds for each input and method, then sum.')
    print('Rotation totals by round, with all families included')
    print('baseline','metric',*(f'round{n}' for n in rounds),'wins',sep='\t')

    def saving(used, base, t, sample_rounds, reducer=sum):
        def total(m):
            return sum(reducer(int(data[k,n,m][t+'_ns']) for n in sample_rounds) for k in used)
        return 100*(1-total(COURSE)/total(base))

    for base in BASES:
        for t in ('wall','cpu'):
            deltas = [saving(keys,base,t,[n]) for n in rounds]
            print(base,t,*(f'{p:+.2f}' for p in deltas),sum(p>0 for p in deltas),sep='\t')

    print('Sensitivity to omitting one test family at a time, without retraining')
    print('omitted','inputs','baseline','wall_total','cpu_total','exit_total',
          'wall_case_medians','cpu_case_medians',sep='\t')
    for omitted in ['none']+families:
        used = [k for k in keys if k[0]!=omitted]
        for base in BASES:
            values = [saving(used,base,t,rounds) for t in ('wall','cpu','exit')]
            values += [saving(used,base,t,rounds,median) for t in ('wall','cpu')]
            print(omitted,len(used),base,*(f'{p:+.2f}' for p in values),sep='\t')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path,nargs='?',default=Path('evidence/practice43/final'))
    audit(p.parse_args().folder)
