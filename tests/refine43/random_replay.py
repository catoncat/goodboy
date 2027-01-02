"""Exploratory resampling after the last exam. No test labels enter the fits.

Keep 87 distinct original lesson groups in every draw. Neither arm adds
sibling edits. An arm may have a different row count because the training
objective uses group maxima. Fixed seeded ranks make each draw repeatable.
"""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from hashlib import sha256
import csv, tempfile
from collect import R, ROOT, G, run
from probe_exam import reference

DRAWS = 32

def study():
    data=(R/'probe/pairs.txt').read_text()
    groups=[s+'end\n' for s in data.split('end\n')[:-1]]
    with (R/'probe/index.tsv').open() as f:
        keys=[(r['family'],int(r['index'])) for r in csv.DictReader(f,delimiter='\t')]
    assert len(groups)==len(keys)==len(set(keys))==622 and ''.join(groups)==data
    targets=[]
    for line in (R/'siblings.txt').read_text().splitlines():
        if line.startswith('study '):break
        family,idx,_,winner,*_=line.split()
        if winner!='neither':
            targets.append(keys.index((family,int(idx))))
    eligible=defaultdict(list)
    for i,row in enumerate(groups):
        info=row.splitlines()[0].split()
        if info[1]!='65' and info[4].count('0')>=2:
            eligible[keys[i][0]].append(i)
    pool=sorted(i for ids in eligible.values() for i in ids)
    assert len(pool)==364 and len(targets)==len(set(targets))==87 and set(targets)<=set(pool)
    assert ''.join(groups[i] for i in targets)==(R/'renew/replay.txt').read_text()
    return data,groups,targets,Counter(keys[i][0] for i in targets),eligible,pool

def draw(i,pool,take):
    # Random ordering independent of representations, costs and labels.
    def rank(n):
        return sha256(f'refine43-2027-{i}-{n}'.encode('ascii')).digest()
    return sorted(pool,key=rank)[:take]

def train():
    data,groups,targets,quotas,by_family,pool=study()
    models=[]
    with tempfile.TemporaryDirectory(prefix='gb-replay-') as d:
        fit=Path(d)/'fit'
        run(G,'release',fit,ROOT/'tools/refine43/fit.boy')
        for arm in ('uniform','by_family'):
            for seed in range(DRAWS):
                if arm=='uniform':
                    ids=draw(seed,pool,87)
                else:
                    ids=[i for f,n in quotas.items() for i in draw(seed,by_family[f],n)]
                assert len(set(ids))==len(ids)==87
                extra=''.join(groups[i] for i in sorted(ids))
                card=run(fit,stdin=data+extra).strip()
                models.append((arm,seed,len(set(ids)&set(targets)),card))
    return models

def exam():
    tasks=defaultdict(dict)
    with (R/'final/trials.tsv').open() as f:
        for row in csv.DictReader(f,delimiter='\t'):
            if row['view']=='original':
                tasks[(row['family'],row['index'])][int(row['method'])]=row
    assert len(tasks)==46 and all(len(t)==26 for t in tasks.values())
    return tasks

def bill(card,tasks):
    costs=Counter()
    checks=expanded=steps=0
    for (family,i),rows in tasks.items():
        x=[int(rows[0]['x'+str(j)]) for j in range(21)]
        method,probes=reference(card,x)
        r=rows[method]
        assert int(r['retry'])==0
        costs[family]+=int(r['estimate'])+2*probes
        checks+=int(r['checks'])+probes
        expanded+=int(r['expanded'])
        steps+=int(r['step'])+probes
    return (sum(costs.values()),checks,expanded,steps,*(costs[f] for f in sorted(costs)))

def main():
    models=train()
    tasks=exam()
    print('arm seed overlap card estimate checks expanded step final1 final2 final3')
    out=defaultdict(list)
    for tag in ('new','replay'):
        card=(R/'renew'/(tag+'.mem')).read_text().strip()
        b=bill(card,tasks)
        assert b[0]=={'new':663482,'replay':658961}[tag]
        print(tag,'-',87,card,*b)
        out[tag].append(b)
    for arm,seed,overlap,model in models:
        b=bill(model,tasks)
        print(arm,seed,overlap,model,*b)
        out[arm].append(b)
    for arm in ('uniform','by_family'):
        print(arm,'cards',len({m for a,_,_,m in models if a==arm}))
        for j,label in enumerate(('estimate','checks','expanded','step','final1','final2','final3')):
            values=[b[j] for b in out[arm]]
            v=out['replay'][0][j]
            wins=sum(v<t for t in values)
            ties=values.count(v)
            print(label,'min median max',min(values),median(values),max(values),
                  'targeted old groups W/T/L',wins,ties,DRAWS-wins-ties)

if __name__=='__main__':
    main()
