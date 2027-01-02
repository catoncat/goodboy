"""Checked numeric library, five workloads and optional state-level validation."""
import argparse
from itertools import combinations
import json
import math
from pathlib import Path
import random
import runpy
from statistics import median
import struct
import subprocess
import tempfile
import time
from api_numbers import api, good, invoke

ROOT = Path(__file__).resolve().parents[1]
JOBS = ROOT/'fighters/goodboy/jobs'
NAMES = ('sieve', 'trees', 'life', 'matrix', 'nbody')

def questions(upstream):
    sizes = dict(s.split(' ', 1) for s in (ROOT/'tests/sizes.txt').read_text().splitlines())
    ref = json.loads((ROOT/'evidence/v3/v7.json').read_text())['answers']
    rows = [(f'{job} {2774813107+i*7919} {sizes[job]}', ref[job][i]) for job in NAMES for i in range(24)]
    held = json.loads((ROOT/'evidence/v3/blind-inputs.json').read_text())
    rows.extend((q,a) for group in held.values() for q,a in group if q.split()[0] in NAMES)
    oracle = runpy.run_path(str(upstream/'engine/oracle.py'))['answer']
    rng = random.Random(0x4112c0de)
    def check(query):
        rows.append((query, oracle(query)))
    for n in [*range(400), *[p*p+off for p in (23,37,97,151,311) for off in range(-3,4)]]:
        check(f'sieve 0 {n}')
    for size in [0,1,2,3,4,5,7,8,15,16,17,24,29,31,32,33]:
        check(f'life {rng.getrandbits(32)} {size} {rng.randrange(0,11)}')
        check(f'matrix {rng.getrandbits(32)} {size}')
    for depth in range(12):
        for rounds in (0,1,3):
            check(f'trees {rng.getrandbits(32)} {depth} {rounds}')
    for steps in [0,1,2,11,150,713,955]:
        check(f'nbody {rng.getrandbits(32)} {steps}')
    return rows

def orbits(seed, steps):
    # Compute every velocity before moving any body. Reproduce 0.3's final
    # energy summation order with separate position, velocity and mass arrays.
    sun = 4*math.pi*math.pi
    x = [0.]
    for _ in range(4):
        seed = (1664525*seed + 1013904223) & 0xffffffff
        x.append(3*len(x) + (seed >> 24)/256)
    pos = [[u,0.,u/16] for u in x]
    v = [[0.,math.sqrt(sun/u) if u else 0.,0.] for u in x]
    m = [sun]+[sun/(1000*i) for i in range(1,5)]
    pairs = list(combinations(range(5),2))
    for _ in range(steps):
        for i,j in pairs:
            dx = [a-b for a,b in zip(pos[i],pos[j])]
            r2 = dx[0]*dx[0] + dx[1]*dx[1] + dx[2]*dx[2]
            pull = .01 / (r2 * math.sqrt(r2))
            p,q = m[j]*pull,m[i]*pull
            for k in range(3):
                v[i][k] -= dx[k]*p
                v[j][k] += dx[k]*q
        for a,b in zip(pos,v):
            for k in range(3):
                a[k] += .01*b[k]
    energy = 0.
    for i in range(5):
        yield from (*pos[i], *v[i], m[i])
        a,b,c = v[i]
        energy += m[i]*(a*a+b*b+c*c)/2
        for j in range(i+1,5):
            a,b,c = [u-w for u,w in zip(pos[i],pos[j])]
            energy -= m[i]*m[j]/math.sqrt(a*a+b*b+c*c)
    yield energy

def states(compiler, tmp):
    source = (JOBS/'nbody.boy').read_text()
    marker = '    return u32(abs(energy)'
    if source.count(marker)!=1:
        raise ValueError('review the state probe after the nbody source change')
    probe = '    each i in 5u {\n' + ''.join(f'print(show(bodies[i].{name}));\n' for name in ('x','y','z','vx','vy','vz','mass'))
    src, app = tmp/'states.boy', tmp/'states'
    src.write_text(source.replace(marker, probe+'}\n    print(show(energy));\n'+marker))
    rng = random.Random(0x90512)
    rows = [(seed, n) for seed in (0,1,0xffffffff,rng.getrandbits(32)) for n in (0,1,2,31,97,478)]
    rows.extend((rng.getrandbits(32),rng.randrange(300,900)) for _ in range(8))
    batch = ''.join(f'nbody {seed} {n}\n' for seed,n in rows)
    expected = [list(orbits(*q)) for q in rows]
    for mode in ('build','release'):
        good([compiler,mode,app,JOBS/'aux.boy',src])
        readings = iter(good([app],input=batch).splitlines())
        for query,wanted in zip(rows,expected,strict=True):
            got = [float(next(readings)) for _ in range(36)]
            for i,(x,y) in enumerate(zip(got,wanted,strict=True)):
                if struct.pack('d',x)!=struct.pack('d',y):
                    raise ValueError((query,i,x,y))
            next(readings)
        if next(readings,None) is not None:
            raise ValueError('unexpected extra output')
    print(f'nbody: {len(rows)} independent trajectories x 36 binary64 values matched bit for bit in both builds')

def probe(compiler, tmp, previous):
    """Compare the two source trees using the same release compiler and library."""
    names = ('sieve', 'trees', 'nbody', 'matrix', 'life')
    official = dict(s.split(' ',1) for s in (ROOT/'tests/sizes.txt').read_text().splitlines())
    alternate = dict(sieve='271827', trees='15 3', nbody='9391', matrix='91', life='139 11')
    rng = random.Random(33333233)
    apps = []
    try:
        for i,source in enumerate((previous, JOBS)):
            app = tmp/f'run{i}'
            good([compiler,'release',app,*(source/(n+'.boy') for n in ('aux', *names))])
            apps.append(subprocess.Popen([app], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True))
        for sizes in (official,alternate):
            for job in names:
                times = [[],[]]
                for r in range(9):
                    batch = ''.join(f'{job} {rng.getrandbits(32)} {sizes[job]}\n' for _ in range(12))
                    outputs = []
                    for i in ((0,1) if r % 2 else (1,0)):
                        app = apps[i]
                        start = time.perf_counter_ns()
                        app.stdin.write(batch)
                        app.stdin.flush()
                        outputs.append([app.stdout.readline() for _ in range(12)])
                        times[i].append((time.perf_counter_ns()-start)/12000)
                    if not all(outputs[0]) or outputs[0] != outputs[1]:
                        raise ValueError((batch,outputs))
                old,new = (t[1:] for t in times)
                speedup = median(a/b for a,b in zip(old,new,strict=True))
                print(f'{job} {sizes[job]}: {median(old):.2f} -> {median(new):.2f} us, {speedup:.3f}x',flush=True)
    finally:
        for app in apps:
            app.stdin.close()
            app.wait(timeout=10)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler',nargs='?',type=Path,default=ROOT/'build/goodboy')
    parser.add_argument('--upstream',type=Path,default=ROOT/'build/repos/leaderboards')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--api-only',action='store_true')
    mode.add_argument('--probe',type=Path,metavar='OLD_JOBS',help='time against previous job sources')
    opt=parser.parse_args()
    compiler=opt.compiler.resolve()
    with tempfile.TemporaryDirectory(prefix='goodboy-numbers-') as folder:
        tmp=Path(folder)
        if opt.probe:
            return probe(compiler,tmp,opt.probe)
        api(compiler,tmp)
        if opt.api_only: return
        rows=questions(opt.upstream)
        files=[JOBS/'aux.boy',*(JOBS/(j+'.boy') for j in NAMES)]
        batch=''.join(q+'\n' for q,a in rows)
        for mode in ('build','release'):
            app=tmp/mode
            good([compiler,mode,app,*files])
            result=good([app],input=batch).splitlines()
            for (q,want),got in zip(rows,result,strict=True):
                if got!=want and not (q.startswith('nbody ') and abs(int(got,16)-int(want,16))<=1):
                    raise ValueError((q,want,got))
            for bad in ('matrix 1 65536','life 1 65536 0','trees 1 31 1','sieve 1 4294967295'):
                if invoke([app],input=bad+'\n').returncode!=2:
                    raise ValueError(bad)
            print(f'{mode}: {len(rows)} answers, including 120 published and 40 alternate inputs, 4 overflow traps')
        states(compiler,tmp)

if __name__=='__main__':
    main()
