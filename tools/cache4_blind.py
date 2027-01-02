"""Fresh LRU workloads on the two full Linux releases. Never edit the tested kit."""
import argparse
from collections import OrderedDict
from hashlib import sha256
import json
from pathlib import Path
import random
import runpy
import shutil
from statistics import geometric_mean,median
import subprocess
import tempfile

from duel import measure

root = Path(__file__).resolve().parents[1]
# Earlier runs used the last cross-check seed for all generated requests.
# Reproduce that stream by default and honor an explicit independent seed.
DEFAULT_SEED = 0xffffffff

def ttl_answer(line):
    # The upstream change oracle scans the entire room at every step. Use an
    # independent ordered map on the larger, non-arena workloads. Differential
    # checks on small rooms are required before using this reference.
    x,room,steps=map(int,line.split()[1:])
    kept=OrderedDict()
    h=0
    for now in range(steps):
        x=(x*1664525+1013904223)&0xffffffff
        key=(x>>8)%(room*2)
        entry=kept.pop(key,None)
        if entry is not None and now-entry[1]<room:
            kept[key]=entry
            value=entry[0]
        else:
            if len(kept)==room:
                kept.popitem(last=False)
            kept[key]=(x,now)
            value=1
        h=(31*h+value)&0xffffffff
    return f'{h:08x}'

def compare(kit,engine,clock,tas,variant=None,seed=DEFAULT_SEED):
    oracle=runpy.run_path(str(engine/'oracle.py'))
    for size in (2,3,7,19,37,127,521):
        for check_seed in (0,1,0x71dab1,0xffffffff):
            q=f'lru {check_seed} {size} {4*size+89}'
            if ttl_answer(q)!=oracle['changed'](q):
                raise ValueError(q)
    with tempfile.TemporaryDirectory() as work:
        tmp=Path(work)
        copy=tmp/'kit'
        shutil.copytree(kit,copy)
        source=tmp/'objects.c'
        if variant is None:
            # Only this historical rewrite needs the original 0.4 source shape.
            from cache4 import body,choice,head,mark,select
            source.write_text(head+mark+body.replace(choice,select))
        else:
            source.write_text(variant.read_text())
        subprocess.run(['musl-gcc','-std=c11','-O3','-Wall','-Wextra','-Werror',
                        '-ffp-contract=off','-fno-math-errno','-march=armv8-a+crypto','-mtune=neoverse-n2',
                        '-ffunction-sections','-fdata-sections','-fPIC','-I'+str(copy/'include'),
                        '-c',source,'-o',copy/'lib/objects.o'],check=True)
        fighter=root/'fighters/goodboy'
        jobs=sorted((fighter/'jobs').glob('*.boy'))
        tests=sorted((fighter/'tests').glob('*.boy'))
        rng=random.Random(seed)
        readings={}
        for changed in (False,True):
            programs={}
            inputs=[fighter/'changes/lru.boy' if changed and j.name=='lru.boy' else j for j in jobs]
            for tag,path in [('current',kit),(variant.stem if variant else 'select',copy)]:
                exe=tmp/tag
                subprocess.run([path/'goodboy','release',exe,*inputs],check=True)
                if not changed: subprocess.run([exe,'--test',*tests],check=True)
                programs[tag]=exe
                print(changed,tag,sha256(exe.read_bytes()).hexdigest(),flush=True)
            if not changed and tas: programs['tas']=tas
            for cap,n in [(2,1687),(83,23531),(413,38579),(1987,100013),(5573,163811),(32003,61039)]:
                asks=[f'lru {rng.getrandbits(32)} {cap} {n}' for _ in range(5)]
                reference=oracle['answer'] if not changed else oracle['changed'] if cap<=83 else ttl_answer
                expect=list(map(reference,asks))
                rec=readings[f'{int(changed)}-{cap}-{n}']={p:[] for p in programs}
                names=list(programs)
                for i in range(6):
                    run=names[i%len(names):]+names[:i%len(names)]
                    if i>=3 and len(names)==3: run.reverse()
                    for p in run:
                        rec[p].append(measure(clock,tmp,programs[p],asks,expect,.07))
        return readings

def show(readings):
    for changed in ('0','1'):
        ratios=[]
        for key,record in readings.items():
            if key[0]!=changed: continue
            times={t:median(r['ns'] for r in measures)/1000 for t,measures in record.items()}
            alternative, = set(times)-{'current','tas'}
            ratios.append(times['current']/times[alternative])
            print(f'{key:20}',*(f'{k} {v:7.2f} us' for k,v in times.items()), f'{ratios[-1]:.3f}x')
        print(f'TTL={changed}: {sum(r>1 for r in ratios)}/{len(ratios)} faster, {geometric_mean(ratios):.3f}x')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kit',type=Path)
    parser.add_argument('--engine',type=Path)
    parser.add_argument('--clock',type=Path)
    parser.add_argument('--tas',type=Path)
    parser.add_argument('--variant',type=Path)
    parser.add_argument('--seed',type=int,default=DEFAULT_SEED)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if args.kit:
        result=compare(args.kit.resolve(),args.engine.resolve(),args.clock.resolve(),args.tas.resolve() if args.tas else None,args.variant,args.seed)
        args.out.write_text(json.dumps(result,indent=1)+'\n')
    show(json.loads(args.out.read_text()))
