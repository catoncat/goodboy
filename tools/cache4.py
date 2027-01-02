"""Recheck the cache selection branch on a second compiler, independently of the kit."""
import argparse
from collections import defaultdict
import csv
import os
from pathlib import Path
import shlex
from statistics import median
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
original = (root/'stdlib/objects.c').read_text()
head, mark, body = original.partition('U lru_read_or_fill(')
assert mark
choice = '''U victim = cache->size == cache->capacity ? cache->slots[cache->root].newer : 0;
        victim = present ? key + 1 : victim;'''
mask = '''U oldest = cache->slots[cache->root].newer;
        U full = cache->size == cache->capacity;
        U victim = ((key + 1u) & -present) | (oldest & -(full & !present));'''
select = '''U oldest = cache->slots[cache->root].newer;
        U evict = oldest & -(U)(cache->size == cache->capacity);
        U victim = evict ^ ((evict ^ (key + 1u)) & -present);'''
assert body.count(choice)==1

def report(path):
    with path.open() as stream:
        groups = defaultdict(list)
        for row in csv.DictReader(stream):
            groups[row['pattern']].append([float(row[k])/1000 for k in ('old_ns','current_ns','mask_ns','select_ns')])
    print('microseconds / trace        old    current       mask     select  current/mask current/select')
    for k,sets in groups.items():
        values = [median(a) for a in zip(*sets, strict=True)]
        print(f'{k:20}',*(f'{x:10.2f}' for x in values),*(f'{values[1]/x:10.3f}x' for x in values[2:]))

def study(out):
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)
        flags=shlex.split(os.environ.get('CC','cc'))+['-std=c11','-O3','-Wall','-Wextra','-Werror',
                '-fPIC','-ffunction-sections','-fdata-sections','-Istdlib','-Iruntime']
        flags+=shlex.split(os.environ.get('CACHE_FLAGS',''))
        def compile_one(*args):
            subprocess.run([*flags,*args,'stdlib/core.c','-o',dest/'run'],check=True,cwd=root)
        for code in (mask,select):
            (dest/'ops.c').write_text(head+mark+body.replace(choice,code))
            compile_one('tests/cache3.c',dest/'ops.c')
            subprocess.run([dest/'run'],check=True)
        ops=original + '\nU cache3_tail('+body.replace(choice,mask)+'\nU cache3_zero('+body.replace(choice,select)
        (dest/'ops.c').write_text(ops)
        bench=(root/'tools/cache3.c').read_text().replace('seed=0xc038df1u','seed=0x741ad5fu')
        bench=bench.replace('return run(p, seed, cache3_recent);','return run(p, seed, lru_read_or_fill);')
        bench=bench.replace('recent_ns,tail_ns,zero_ns','current_ns,mask_ns,select_ns')
        (dest/'trace.c').write_text(bench)
        compile_one('-DCACHE3_SECOND',dest/'trace.c',dest/'ops.c')
        with out.open('wb') as stream:
            subprocess.run([dest/'run'],check=True,stdout=stream)
    report(out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    m=p.add_mutually_exclusive_group(required=True)
    m.add_argument('--out',type=Path)
    m.add_argument('--read',type=Path)
    m.add_argument('--export',choices=('mask','select'))
    args=p.parse_args()
    if args.out: study(args.out)
    elif args.read: report(args.read)
    else: print(head+mark+body.replace(choice, mask if args.export=='mask' else select),end='')
