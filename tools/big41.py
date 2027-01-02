"""Measure the same checked bigint program with one kernel change at a time."""
import argparse
import json
import os
from pathlib import Path
import random
import resource
from statistics import median
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MASK = 2**32-1


def old_source(p):
    if p.suffix=='.c':
        return p.read_text()
    with tarfile.open(p) as src:
        entry, = [f for f in src if f.name.endswith('/stdlib/library.c') and f.isfile()]
        return src.extractfile(entry).read().decode()


def variants(old):
    current = (ROOT/'stdlib/library.c').read_text()

    def segment(code, start, end):
        return code[code.index(start):code.index(end)]
    start, finish = '// Little-endian', '// JSON lexical'
    yield 'old', current.replace(segment(current,start,finish),segment(old,start,finish))
    decimal = 'char *big_decimal('
    yield 'scalar_digits', current.replace(segment(current,decimal,finish),segment(old,decimal,finish))
    yield 'one_row', current.replace(segment(current,'    U i=0;\n    for (; n-i>=4;','    for (; i<n; ++i)'), '    U i=0;\n')
    head = 'static void convolution('
    cut = current.index('{',current.index(head))+1
    yield 'direct', current[:cut]+'''
    memset(col,0,(n+m)*sizeof *col);
    add_rows(col,a,n,b,m);
}

'''+current[current.index('static U mul_into'):]
    yield 'full', current


def answers(seed, n, rounds):
    total = 0
    for _ in range(rounds):
        x = y = 1
        for i in range(2*n):
            seed = (1664525*seed + 1013904223) & MASK
            if i<n:
                x *= seed | 1
            else:
                y *= seed | 1
        h=2166136261
        for c in str(x*(y+1)).encode():
            h=((h^c)*16777619) & MASK
        total=(31*total+h) & MASK
    return f'{total:08x}'


def measure(args, cwd):
    kit=args.kit.resolve()
    jobs=ROOT/'fighters/goodboy/jobs'
    cc=os.environ.get('CC','cc')
    cfile=cwd/'app.c'
    cfile.write_bytes(subprocess.check_output([kit/'goodboy','emit',jobs/'aux.boy',jobs/'bigint.boy']))
    objects=[p for p in sorted((kit/'lib').glob('*.o')) if p.name!='library.o']
    apps={}
    for name,source in variants(old_source(args.baseline)):
        path=cwd/'library.c'
        path.write_text(source)
        apps[name]=cwd/name
        subprocess.run([cc,'-O3','-ffp-contract=off','-std=c11','-Werror','-I'+str(kit/'include'),
                        cfile,path,*objects,'-lm','-o',apps[name]],check=True)
    def now():
        u=resource.getrusage(resource.RUSAGE_CHILDREN)
        return u.ru_stime+u.ru_utime
    rng=random.Random(41096331)
    raw={}
    for n,rounds in [(31,40),(101,19),(200,40),(257,24),(431,11),(903,3)]:
        seeds=[rng.getrandbits(32) for _ in range(5)]
        queries=''.join(f'bigint {s} {n} {rounds}\n' for s in seeds).encode()
        expected=''.join(answers(s,n,rounds)+'\n' for s in seeds).encode()
        obs=raw[f'{n}x{rounds}']={name:[] for name in apps}
        order=list(apps)
        for repeat in range(args.pairs+1):
            rng.shuffle(order)
            for name in order:
                start=now()
                output=subprocess.check_output([apps[name]],input=queries,timeout=30)
                us=(now()-start)*1e6/len(seeds)
                if output!=expected:
                    raise ValueError(f'wrong answer {name} {n}x{rounds}')
                if repeat:
                    obs[name].append(round(us,2))
    return raw


def report(raw):
    for size,row in raw.items():
        print(size,'  '.join(f'{label} {median(values):.1f}' for label, values in row.items()))
        print('  median paired old / full',round(median(a/b for a,b in zip(row['old'],row['full'],strict=True)),3),
              'wins',sum(a>b for a,b in zip(row['old'],row['full'],strict=True)),'of',len(row['full']))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',type=Path,default=ROOT/'dist/goodboy-0.4.0-dev.tar.gz')
    p.add_argument('--kit',type=Path,default=ROOT/'build')
    p.add_argument('--pairs',type=int,default=7)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--read',type=Path)
    mode.add_argument('--out',type=Path)
    args=p.parse_args()
    if args.read:
        report(json.loads(args.read.read_bytes()))
    else:
        sys.set_int_max_str_digits(50000)
        with tempfile.TemporaryDirectory(prefix='gb-big41-') as d:
            result=measure(args,Path(d))
        with args.out.open('x') as f:
            json.dump(result,f,indent=2)
            f.write('\n')
        report(result)
