"""Equal numbers of samples per family, with two constant decisions as controls."""
import argparse
from hashlib import sha256
import json
from math import log
from pathlib import Path
import random
from statistics import median,geometric_mean
import subprocess
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]

def workload():
    # Include distinct starting phases for identical observation tuples, and
    # both tiny and large tables. All sizes are examples for profiling only.
    for p in (3,7,11,14,16,20):
        w=1<<p
        for step,n,x in [(1,w,w-1),(1,w,w//2),(3,w+1,21),
                         (w-1,w-1,47),(5,w*2+3,17),(w//4,4095,19),
                         (w//8,65537,15),(1,127,3),(7,63517,17),
                         (1,1974,66),(3,80079,w//3)]:
            if 0<n<=1<<20:
                yield n,p,step,x,x&1


def read(data):
    observations={}
    for rnd,i,mode,q,elapsed,reps in data['raw']:
        observations.setdefault((mode,q),{}).setdefault(i,[]).append(elapsed/reps)
    times={k:[median(by[i]) for i in range(len(data['cases']))] for k,by in observations.items()}
    for runs in observations.values():
        assert all(len(r)==data['rounds'] for r in runs.values())
    return times


def report(data):
    times=read(data)
    ref=times[0,0]
    selected={}
    for mode in sorted(set(m for m,q in times)):
        scores=[]
        for m,q in times:
            if m!=mode: continue
            ratios=[a/b for a,b in zip(ref,times[m,q],strict=True)]
            scores.append((geometric_mean(ratios),q))
        best,q=max(scores)
        selected[mode]=q
        print('family',mode,'selected',q,'training geomean',round(best,4),
              'grid',[(k,round(x,3)) for x,k in sorted(scores,key=lambda pair:pair[1])])
    return selected


def train(args):
    configs={0:[0],9:[0],1:[0,25,75,100,125,200],2:[0,32,96,256,512,2048],
             3:[100,105,125,150,200,350]}
    if args.stage==2:
        configs[4]=[0,8,32,128,512,8192]
        configs[5]=configs[6]=[0]
        configs[7]=configs[4]
    cases=list(workload())
    samples=[]
    rng=random.Random(626316)
    for rnd in range(args.rounds):
        order=list(range(len(cases))); rng.shuffle(order)
        for i in order:
            plans=[(m,q) for m,values in configs.items() for q in values]
            rng.shuffle(plans)
            for m,q in plans:
                samples.append((i,*cases[i],m,q,rnd))
    with TemporaryDirectory() as d:
        app=Path(d)/'probe'
        subprocess.run(['cc','-O3','-std=c11','-Wall','-Wextra','-Werror','-I',ROOT/'runtime',
                        *(['-include',HERE/'stage1.h'] if args.stage==1 else []),
                        HERE/'train.c',ROOT/'runtime/order.c','-o',app],check=True)
        lines=subprocess.check_output([app],input=''.join(' '.join(map(str,s))+'\n' for s in samples),
                                      text=True,timeout=150)
    raw=[list(map(int,s.split())) for s in lines.splitlines()]
    assert len(raw)==len(samples)
    result=dict(stage=args.stage,rounds=args.rounds,cases=cases,raw=raw,
                source={name:sha256((HERE/name).read_bytes()).hexdigest()
                        for name in (('stage1.h','cycle.h','train.c') if args.stage==1
                                     else ('policy.h','cycle.h','rotate.h','train.c'))})
    result['selected']=report(result)
    args.out.write_text(json.dumps(result,separators=(',',':'))+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rounds',type=int,default=5)
    p.add_argument('--stage',type=int,choices=[1,2],default=1)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--out',type=Path)
    g.add_argument('--read',type=Path)
    args=p.parse_args()
    if args.read: report(json.loads(args.read.read_bytes()))
    else: train(args)
