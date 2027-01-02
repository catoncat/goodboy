"""Check the frozen 160 inputs plus two one-insert snapshot controls.

Pass --program as often as needed to run external binaries. The other
checks work from the archived evidence without any installed toolchain.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import subprocess
from statistics import median, geometric_mean
from v3_report import load


def tree_case(seed,n):
    # Independent, immutable path-copying tree. Compare the two ways to
    # express the endpoint condition on a missing key.
    def roll():
        nonlocal seed
        seed = (seed * 1664525 + 1013904223) & 0xffffffff
        return seed

    def insert(t, key):
        if t is None:
            return key,None,None
        v,l,r=t
        if key==v:
            return t
        return (v,insert(l,key),r) if key<v else (v,l,insert(r,key))

    tree=None
    versions=[]
    for _ in range(n):
        tree=insert(tree,roll() >> 12)
        versions.append(tree)
    real=zero=0
    different=[]
    for i in range(n):
        ver=roll()%n
        k=roll()>>12
        node=versions[ver]
        while node is not None:
            x,l,r=node
            if x==k:
                break
            node=l if k<x else r
        if k==0 and x:
            different.append((i,ver+1,x))
        real=(31*real+x)&0xffffffff
        zero=(31*zero+(x if k else 0))&0xffffffff
    return f'{real:08x}',f'{zero:08x}',different


def accepted(q,want,got):
    if got==want:
        return True
    return q.startswith('nbody ') and len(got)==8 and abs(int(got,16)-int(want,16))<=1


def main():
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--program', action='append', type=Path, default=[])
    args=ap.parse_args()
    cases=load('v42/fresh-cases.json')
    measured=load('v42/fresh.json')
    pairs=[item for group in cases['cases'].values() for item in group]
    assert len(pairs)==160 and set(measured)==set(cases['cases'])
    q,want=pairs[88]
    assert q=='snapshots 389580926 4733'
    print('Replaying a lookup of the absent key 0')
    for seed,n in [(389580926,4733),(1869465083,1),(2110910666,1)]:
        a,b,where=tree_case(seed,n)
        if n!=1:
            assert a==want
        else:
            pairs.append((f'snapshots {seed} {n}',a))
        print(seed,n,'last visited',a,'early exit',b,'(lookup index, version, endpoint)',where)
    for app in args.program:
        proc=subprocess.run([app.resolve()],input=''.join(q+'\n' for q,w in pairs),
                            text=True,capture_output=True,check=True,timeout=120)
        wrong=[(i,q,w,g) for i,((q,w),g) in enumerate(zip(pairs,proc.stdout.splitlines(),strict=True),1)
               if not accepted(q,w,g)]
        print(app.name,sha256(app.read_bytes()).hexdigest(),160-sum(i<=160 for i,*_ in wrong),
              '/160, differences including controls',wrong)
        if sha256(app.read_bytes()).hexdigest()==cases['binary_sha256']:
            assert not wrong
    ratios={}
    for key,row in measured.items():
        assert all(len(samples)==3 for samples in row.values())
        bad={name:[x['error'] for x in samples if 'error' in x] for name,samples in row.items()}
        assert not bad['final']
        if bad['tas7']:
            print('Excluded',key,bad['tas7'][0])
            continue
        ratios[key]=median(x['ns'] for x in row['tas7'])/median(x['ns'] for x in row['final'])
    print('Faster',sum(r>1 for r in ratios.values()),'of',len(ratios),
          'comparable groups, geometric mean',round(geometric_mean(ratios.values()),3))
    print('Slower groups',[(k,round(r,4)) for k,r in ratios.items() if r<1])
    hot=load('v42/hot.json')
    print('Alternating short measurements, microseconds and paired ratios')
    for job,row in hot.items():
        a,b,c=(row[k] for k in ('v41','final','tas7'))
        print(f'{job:11s}',*(f'{median(s)/1000:8.2f}' for s in (a,b,c)),end=' ')
        for baseline in a,c:
            ratios=[x/y for x,y in zip(baseline,b,strict=True)]
            print(f'{median(ratios):6.3f}x {sum(x>1 for x in ratios):2d}/{len(ratios)}',end='  ')
        print()

if __name__ == '__main__':
    main()
