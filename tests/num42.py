"""Check prime streams, wheel boundaries, bit counts and object dispatch."""
import argparse
from math import isqrt
from pathlib import Path
import random
import runpy
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 32) - 1
FIGHTER = ROOT/'fighters/goodboy'


def reference(queries):
    # A conventional full byte-per-integer sieve, with one running checksum.
    targets = sorted((n + seed % 1000, index) for index, (seed,n) in enumerate(queries))
    last = targets[-1][0]
    flags = bytearray([1])*(last+1)
    flags[:2] = bytes(2)
    for p in range(2,isqrt(last)+1):
        if flags[p]:
            flags[p*p::p] = bytes(len(range(p*p,last+1,p)))
    total, j = 0, 0
    answers = [0]*len(queries)
    for end, index in targets:
        while j <= end:
            if flags[j]:
                total = (31*total+j) & MASK
            j += 1
        answers[index] = total
    return answers


def batches():
    rng = random.Random(17214661)
    # Tail bits, the 385-word period, squares of small and large primes.
    at = set(range(1025))
    for mid in [96*i for i in [30,31,32,33,384,385,386,770,1155,2201]]:
        at.update(range(mid-8,mid+9))
    for p in (5,7,11,13,17,19,29,101,199,311,997,1009,1223):
        at.update(range(p*p-2,p*p+3))
    pairs = [(0,n) for n in sorted(at)]
    pairs.extend((rng.getrandbits(32),rng.randrange(3,1511327)) for _ in range(43))
    words = [0, MASK] + [1<<j for j in range(32)]
    words += [((rng.getrandbits(32)|1)<<j)&MASK for j in range(32) for _ in range(7)]
    rows = [(f'sieve {x} {n}', y) for (x,n),y in zip(pairs,reference(pairs),strict=True)]
    rows += [(f'low {x}', (x & -x).bit_length()-1 if x else 32) for x in words]
    return rows, len(pairs), len(words)


def test_shapes(compiler, upstream, folder):
    oracle = runpy.run_path(str(upstream/'engine/oracle.py'))
    rng = random.Random(89132509)
    queries = [(x,n) for x in (0,1,37,MASK) for n in (0,1,17,1023,1024,1025)]
    queries.extend((rng.getrandbits(32),rng.randrange(2000,45717)) for _ in range(9))
    queries.extend((rng.getrandbits(32),n) for n in (130017,500000))
    requests = [f'shapes {seed} {n}' for seed,n in queries]
    data = ''.join(q+'\n' for q in requests)
    for side,fn in (('jobs','answer'),('changes','changed')):
        expected = [oracle[fn](q) for q in requests]
        for mode in ('build','release'):
            app = folder/'shapes'
            subprocess.run([compiler,mode,app,FIGHTER/'jobs/aux.boy',FIGHTER/side/'shapes.boy'],
                           check=True)
            got = subprocess.check_output([app],input=data,text=True,timeout=25).splitlines()
            for q,want,answer in zip(requests,expected,got,strict=True):
                if want!=answer:
                    raise ValueError((mode,q,want,answer))
            print(f'{mode}: {len(queries)} {side}/shapes queries matched independent oracle')


def test(compiler,upstream):
    rows,n,w = batches()
    data = ''.join(q+'\n' for q,_ in rows)
    with tempfile.TemporaryDirectory(prefix='num42-') as folder:
        dest = Path(folder)
        app, low = dest/'check',dest/'low.boy'
        low.write_text('job low(x: u32) -> u32 { return trailing_zeros(x); }\n')
        aux = FIGHTER/'jobs/aux.boy'
        for mode in ('build','release'):
            subprocess.run([compiler,mode,app,aux,FIGHTER/'jobs/sieve.boy',low],check=True)
            got = subprocess.check_output([app],input=data,text=True,timeout=45).splitlines()
            for (q,want),answer in zip(rows,got,strict=True):
                if f'{want:08x}' != answer:
                    raise ValueError((mode,q,want,answer))
            bad = subprocess.run([app],input='sieve 1 4294967295\n',capture_output=True,text=True)
            assert bad.returncode == 2 and 'too large' in bad.stderr, bad
            print(f'{mode}: {n} sieve prefixes, {w} bit counts, overflow rejected')
        low.write_text('job low(x: u32) -> u32 { return trailing_zeros(false); }\n')
        bad = subprocess.run([compiler,'check',low],capture_output=True,text=True)
        assert bad.returncode > 0 and 'expected u32' in bad.stderr,bad
        print('trailing_zeros(bool) rejected before execution')
        incorrect = FIGHTER/'broken/types/sieve.boy'
        overrun = FIGHTER/'broken/memory/sieve.boy'
        bad = subprocess.run([compiler,'check',aux,incorrect],capture_output=True,text=True)
        assert bad.returncode > 0 and 'expected u32, got bool' in bad.stderr,bad
        for mode in ('build','release'):
            subprocess.run([compiler,mode,app,aux,overrun],check=True)
            bad = subprocess.run([app],input='sieve 97 1000\n',capture_output=True,text=True)
            assert bad.returncode == 2 and 'index out of bounds' in bad.stderr,bad
        print('Both broken sieve programs rejected')
        if upstream:
            test_shapes(compiler,upstream,dest)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('compiler',nargs='?',type=Path,default=ROOT/'build/goodboy')
    p.add_argument('--upstream',type=Path)
    args=p.parse_args()
    test(args.compiler.resolve(),args.upstream)
