"""Compare two unmodified, paired arena.py recordings at the individual job level."""
import argparse
from statistics import geometric_mean, median
import json
from pathlib import Path
from project import aggregate, costs

def read(p):
    data = json.loads(p.read_text())
    if data['absent'] or any('error' in r for r in data['runs']):
        raise ValueError('missing or failed rounds')
    return data

def jobs(data, skin):
    rows = [r['jobs'] for r in data['runs'] if r['fighter']==skin]
    return {k:median(row[k][0] for row in rows)/1e6 for k in rows[0]}

def describe(data, groups):
    for key in ('racce-native', 'tas-tas'):
        parts=aggregate(data,groups,key)
        print(key, 'expression', parts[0], 'dev', parts[1][0], 'startup',parts[2],
              'peak',round(costs(parts[:5])[3],4),'extra MiB',round(costs(parts[:5])[4],4))
        for run in data['runs']:
            if run['fighter'] != key:
                continue
            print('  round', run['round']+1, '  dev %.2f ms   startup %.3f ms   peak %.4f ms' % (
                sum(run['loop'])/1e6,median(x[0] for x in run['startup'])/1e6,
                geometric_mean(j[0] for j in run['jobs'].values())/1e6))

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('first',type=Path)
    ap.add_argument('latest',type=Path)
    args = ap.parse_args()
    a,b = map(read,(args.first,args.latest))
    groups = list(json.loads((Path(__file__).resolve().parents[1]/'evidence/field.json').read_text())['groups'].values())
    if a['answers']!=b['answers'] or a['rules']!=b['rules'] or a['fighters']['tas-tas']['pins'] != b['fighters']['tas-tas']['pins']:
        raise ValueError('cannot compare different answers, rules or opponents')
    describe(a,groups)
    describe(b,groups)
    early,champ,later,reference = [jobs(run, key) for run in (a,b) for key in ('racce-native','tas-tas')]
    print('\nMedian job time across rounds, in ms. Final column adjusts for TAS drift across runs.')
    print('job             initial     TAS 1   updated     TAS 2    TAS 2/new    (old/TAS 1)/(new/TAS 2)')
    for key in early:
        f,old,t,new = (d[key] for d in (early,champ,later,reference))
        print(f'{key:14} {f:8.4f} {old:9.4f} {t:9.4f} {new:9.4f} {new/t:10.3f}x {f*new/t/old:13.3f}x')
    print('Updated faster on',sum(later[k]<reference[k] for k in later),'of',len(later),'job medians.')
    print('Paired peak speedup across jobs',round(geometric_mean(reference[k]/later[k] for k in later),3))
    print('Without largest win',round(geometric_mean(sorted(reference[k]/later[k] for k in later)[:-1]),3))
if __name__ == '__main__':
    main()
