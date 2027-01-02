"""Rebuild ordinary Goodboy clients after freezing the research policies.

One copy of the released kit, one patched frontend, distinct runtime headers.
Uses the stock release driver. Each application runs in its own process.
"""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
import shutil
from statistics import median,geometric_mean
import subprocess
import sys
import tempfile
from time import monotonic_ns

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(1,str(ROOT/'tools'))
from dispatch42 import manifest
from dispatch_parts42 import PLAN, plan

def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def invoke(argv,inputs,work):
    inp,out,err=(work/n for n in ['input','stdout','stderr'])
    inp.write_bytes(inputs)
    with inp.open('rb') as i,out.open('wb') as o,err.open('wb') as e:
        start=monotonic_ns()
        p=subprocess.Popen(argv,stdin=i,stdout=o,stderr=e)
        pid,status,r=os.wait4(p.pid,0)
        wall=monotonic_ns()-start
        p.returncode=os.waitstatus_to_exitcode(status)
        if p.returncode:
            raise RuntimeError((argv,err.read_text()[:2000]))
    return dict(wall_ns=wall,cpu_us=round((r.ru_utime+r.ru_stime)*1e6),
                rss_bytes=r.ru_maxrss*(1 if sys.platform=='darwin' else 1024)),out.read_bytes()


def frontend(folder):
    kit=folder/'proof'
    kit.mkdir()
    shutil.copytree(ROOT/'compiler',kit/'compiler')
    subprocess.run(['patch','-s','-p1','-i',ROOT/'evidence/v42/masked-rank.patch'],cwd=kit,check=True)
    subprocess.run(['cc','-std=c11','-O3','-Wall','-Wextra','-Werror',
                    kit/'compiler/frontend.c','-o',kit/'goodboy-cc'],check=True)
    shutil.copy2(ROOT/'compiler/goodboy',kit/'goodboy')
    (kit/'goodboy').chmod(0o755)
    (kit/'lib').symlink_to(ROOT/'build/lib')
    (kit/'include').symlink_to(ROOT/'build/include')
    return kit


def make_variant(folder,proof,mode,q):
    kit=folder/f'kit{mode}'
    kit.mkdir()
    for item in ['goodboy','goodboy-cc','lib']:
        (kit/item).symlink_to(proof/item)
    inc=kit/'include'
    shutil.copytree(proof/'include',inc)
    for f in ('policy.h','rotate.h','cycle.h'):
        shutil.copy2(HERE/f,inc/f)
    # The generated C includes the compiler's proven rank header. Add only
    # the optional action, before the whole original path and after shift checks.
    p=inc/'proven_rank.h'
    old=p.read_text()
    anchor='    if (shift >= 32) abort();'
    assert old.count(anchor)==1
    p.write_text('#include "policy.h"\n'+old.replace(anchor,anchor+f"""
    uint32_t final_value;
    if (mag_try({mode}u,{q}u,keys,ids,n,width,reverse,x,a,b,shift,&final_value))
        return final_value;"""))
    return kit


def workloads(seed):
    from holdout import generate
    rng=Random(seed)
    jobs=generate(seed)
    req=[(rng.getrandbits(32),n) for n in (0,1,2,8,9,55,8021,21033,51973,37441)]
    jobs.append(('plan',PLAN,[(f'plan {x} {n}',plan(x,n).strip()) for x,n in req]))
    for name,source,answers in jobs:
        repeat=16
        yield (name,source,[],''.join(q+'\n' for q,_ in answers).encode()*repeat,
               ''.join(w+'\n' for _,w in answers).encode()*repeat,len(answers)*repeat)
    argv,expected=manifest(4093,5,rng)
    yield ('dispatch',(ROOT/'tests/dispatch42.boy').read_text(),argv,b'',expected,1)


def compare(args,work):
    frozen=json.loads(args.frozen.read_bytes())
    assert frozen['stage']==2
    for f,d in frozen['source'].items():
        assert digest(HERE/f)==d
    # The held-out requests are derived from the frozen policy log.
    seed=int(digest(args.frozen)[:16],16)
    proof=frontend(work)
    kits={'release':ROOT/'build','proof':proof}
    labels={1:'threshold',2:'fixed',3:'period',4:'observed',5:'cascade',
            6:'rotate',7:'simple',9:'cycle'}
    for mode,label in labels.items():
        kits[label]=make_variant(work,proof,mode,frozen['selected'][str(mode)])
    rng=Random(seed)
    clients=list(workloads(seed))
    data=dict(freeze=digest(args.frozen),seed=seed,system=sys.platform,
              frontend={name:(kit/'goodboy-cc').stat().st_size for name,kit in kits.items()},
              programs={})
    for name,source,argv,inputs,expected,count in clients:
        file=work/(name+'.boy')
        file.write_text(source)
        row=data['programs'][name]=dict(source=digest(file),queries=count,variants={})
        paths={}
        order=list(kits)
        rng.shuffle(order)
        for label in order:
            cc=kits[label]/'goodboy'
            exe=work/(name+'-'+label)
            paths[label]=exe
            build,_=invoke([cc,'release',exe,file],b'',work)
            emitted=subprocess.check_output([cc,'emit',file])
            stats=row['variants'][label]=dict(build=build,bytes=exe.stat().st_size,
                  binary=digest(exe),affine=emitted.count(b'RC_PROVEN_AFFINE('),runs=[])
            if label!='release': assert stats['affine']>0
            _,got=invoke([exe,*argv],inputs,work)
            assert got==expected,(name,label,'warmup')
        for rnd in range(args.rounds):
            if rnd%2==0: rng.shuffle(order)
            else: order.reverse()
            for label in order:
                metrics,got=invoke([paths[label],*argv],inputs,work)
                assert got==expected,(name,label,rnd)
                row['variants'][label]['runs'].append(metrics)
        print(name,'verified',count,'requests per run',flush=True)
    return data


def report(data):
    print('System',data['system'],'seed',data['seed'],'frontend bytes',
          data['frontend']['release'],data['frontend']['proof'])
    for name,row in data['programs'].items():
        print(name,row['queries'],'requests per process')
        print('policy      cpu us  wall us   rss KiB    bytes  buildCPU_us   vs base  vs proof   wins')
        stats=row['variants']
        for who,s in sorted(stats.items()):
            cpu=[r['cpu_us'] for r in s['runs']]
            wall=median(r['wall_ns'] for r in s['runs'])/1000
            rss=median(r['rss_bytes'] for r in s['runs'])/1024
            ratios=[[r['cpu_us']/n for r,n in zip(stats[label]['runs'],cpu,strict=True)]
                    for label in ('release','proof')]
            print(f"{who:10} {median(cpu):7.0f} {wall:8.0f} {rss:9.0f} {s['bytes']:8d} "
                  f"{s['build']['cpu_us']:12} {median(ratios[0]):9.3f} {median(ratios[1]):9.3f} "
                  f"{sum(x>1 for x in ratios[0])}/{len(cpu)}")
    print('Held-out programs only. Equal weight on median paired CPU ratios.')
    for who in sorted(data['frontend']):
        ratios=[]
        for name in ('panorama','timeline'):
            a=data['programs'][name]['variants']
            ratios.append(median(x['cpu_us']/y['cpu_us'] for x,y in
                          zip(a['release']['runs'],a[who]['runs'],strict=True)))
        print(who,round(geometric_mean(ratios),3))


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--frozen',type=Path,default=ROOT/'evidence/v42/mag-freeze.json')
    p.add_argument('--rounds',type=int,default=8)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--out',type=Path)
    mode.add_argument('--read',type=Path)
    args=p.parse_args()
    if args.read:
        report(json.loads(args.read.read_bytes()))
    else:
        subprocess.run(['make','-s','-j1','kit'],cwd=ROOT,check=True)
        with tempfile.TemporaryDirectory(prefix='goodboy-mag.') as tmp:
            data=compare(args,Path(tmp))
            args.out.write_text(json.dumps(data,indent=1)+'\n')
        report(data)
