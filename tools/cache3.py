"""Rebuild a provisional dense LRU convenience operation, outside the repository."""
import argparse
import csv
from collections import defaultdict
import os
from pathlib import Path
import random
import shlex
from statistics import median
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
FLAGS = ['-std=c11', '-O3', '-ffp-contract=off', '-Wall', '-Wextra', '-Werror']
CC = shlex.split(os.getenv('CC', 'cc'))


def original_objects():
    current = (ROOT/'stdlib/objects.c').read_text()
    prefix, found, rest = current.partition('\nU lru_read_or_fill(')
    if found:
        _, end, after = rest.partition('\n}\n')
        if not end or after.strip():
            raise RuntimeError('Review changed objects.c before extracting its baseline')
    return prefix.rstrip() + '\n'


def stage(temp):
    old = """, value;
        if (!lru_get(&cache, key, tick, &value)) {
            lru_put(&cache, key, x, tick);
            value = 1;
        }
        total = fold(total, value);
"""
    new = ";\n        total = fold(total, lru_read_or_fill(&cache, key, x, tick, 1));\n"
    for subdir, suffix in [('jobs', ''), ('changes', '-change')]:
        src = (ROOT/f'fighters/goodboy/{subdir}/lru.boy').read_text()
        if old not in src and new not in src:
            raise RuntimeError('LRU fixture changed')
        (temp/f'alt-lru{suffix}.boy').write_text(src.replace(old, new))
        (temp/f'base-lru{suffix}.boy').write_text(src.replace(new, old))
    header = (ROOT/'stdlib/objects.h').read_text()
    decl = '''/* Move a live key to the newest position and return its stored value.
   If absent or expired, store value at tick and return on_miss. */
U lru_read_or_fill(Lru *cache, U key, U value, U tick, U on_miss);

'''
    if 'U lru_read_or_fill(' not in header:
        header = header.replace('#endif', decl+'#endif')
    (temp/'alt-objects.h').write_text(header)
    ops = (ROOT/'tools/cache3_ops.h').read_text()
    body = ops[ops.index('U cache3_recent('):ops.index('U cache3_tail(')]
    body = body.replace('cache3_recent', 'lru_read_or_fill')
    body = body.replace('        cache->size += !victim;', '''        // The unused zero slot links to itself. Removing it touches no
        // entry and the extra increment offsets lru_remove's decrement.
        cache->size += !victim;''')
    orig = original_objects()
    (temp/'base-objects.c').write_text(orig)
    (temp/'alt-objects.c').write_text(orig+'\n'+body.rstrip()+'\n')


def compile_c(*args):
    subprocess.run([*CC, *FLAGS, *args, '-Istdlib', '-Iruntime', 'stdlib/core.c'],
                   cwd=ROOT, check=True)


def verify(temp, sanitize=False):
    opts = ['-O1', '-g', '-fsanitize=address,undefined'] if sanitize else []
    exe = temp/'check'
    compile_c(*opts, '-I'+str(temp), 'tests/cache3.c', temp/'alt-objects.c', '-o', exe)
    subprocess.run([exe], check=True)
    invalid = subprocess.run([exe, 'bounds'], capture_output=True, text=True)
    if invalid.returncode != 2 or 'cache key out of bounds' not in invalid.stderr:
        raise RuntimeError('invalid key was not rejected')


def study(temp, save):
    ops = (ROOT/'tools/cache3_ops.h').read_text()
    (temp/'probe.c').write_text(original_objects() + '\n' + ops)
    for mode, params in [('first', []), ('second', ['-DCACHE3_SECOND'])]:
        exe = temp/'probe'
        compile_c(*params, 'tools/cache3.c', temp/'probe.c', '-o', exe)
        raw = subprocess.check_output([exe], text=True)
        samples = defaultdict(list)
        rows = csv.reader(raw.splitlines())
        print(*next(rows))
        for r in rows:
            samples[r[0]].append(list(map(float, r[2:])))
        for label, groups in samples.items():
            med = list(map(median, zip(*groups)))
            print(f'{label:10}', *(f'{med[0]/v:.3f}x' for v in med[1:]))
        if save:
            (ROOT/f'evidence/cache3-{mode}.csv').write_text(raw)


def build(temp, changed, candidate):
    suffix = '-change' if changed else ''
    src = temp/f'alt-lru{suffix}.boy' if candidate else temp/f'base-lru{suffix}.boy'
    module = temp/'module.c'
    with module.open('wb') as output:
        subprocess.run([os.getenv('GOODBOY', 'build/goodboy'), 'emit',
                        'fighters/goodboy/jobs/aux.boy', src], cwd=ROOT, stdout=output, check=True)
    exe = temp/('candidate' if candidate else 'base')
    objects = temp/'alt-objects.c' if candidate else temp/'base-objects.c'
    compile_c('-Wno-unused-function', '-Wno-unused-parameter', '-I'+str(temp),
              module, objects, 'stdlib/driver.c', '-o', exe)
    checks = ROOT/'fighters/goodboy/tests/lru.boy'
    if changed:
        rows = [r.split() for r in (ROOT/'tests/changes.txt').read_text().splitlines() if r.startswith('lru ')]
        checks = temp/'lru.test'
        checks.write_text(''.join(' '.join(r[:-1])+f' 0x{r[-1]}\n' for r in rows))
    subprocess.run([exe,'--test',checks], check=True)
    return exe


def blind(temp, save):
    rng = random.Random(38792381)
    shapes = [(1,3781), (20,2000), (107,7171), (500,40000), (1000,100000),
              (2047,45001), (4096,100000), (17011,43731), (251,101)]
    records = []
    for changed in (False, True):
        binaries = [build(temp, changed, v) for v in (False, True)]
        programs = [subprocess.Popen([exe], stdout=subprocess.PIPE,stdin=subprocess.PIPE)
                    for exe in binaries]
        try:
            for cap, steps in shapes:
                trials = []
                for r in range(10):
                    queries = [f'lru {rng.getrandbits(32)} {cap} {steps}\n'.encode()
                               for _ in range(min(12, 1 + 100000//steps))]
                    replies, times = [], [0, 0]
                    for side in [r&1, 1-(r&1)]:
                        app = programs[side]
                        outputs = []
                        start = perf_counter_ns()
                        for q in queries:
                            app.stdin.write(q)
                            app.stdin.flush()
                            answer = app.stdout.readline()
                            if len(answer) != 9:
                                raise RuntimeError(f'bad answer on {q}')
                            outputs.append(answer)
                        times[side] = (perf_counter_ns()-start)/len(queries)/1000
                        replies.append(outputs)
                    if replies[0] != replies[1]:
                        raise RuntimeError(f'divergence at {cap}/{steps}')
                    records.append((int(changed),cap,steps,r,len(queries),*times))
                    trials.append(times)
                before, after = map(median,zip(*trials))
                print(f'TTL {int(changed)} {cap:6} {steps:6} {before:8.2f} -> {after:8.2f} us  '
                      f'{before/after:.3f}x  {sum(a>b for a,b in trials)}/10')
        finally:
            for app in programs:
                app.stdin.close()
                app.stdout.close()
                if app.wait():
                    raise RuntimeError('LRU program failed')
    if save:
        with (ROOT/'evidence/cache3-blind.csv').open('w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['ttl','capacity','steps','round','requests','old_us','new_us'])
            writer.writerows(records)


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save',action='store_true')
    parser.add_argument('--study',action='store_true')
    parser.add_argument('--sanitize',action='store_true')
    parser.add_argument('--export',type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix='goodboy-cache3-') as folder:
        temp = Path(folder)
        stage(temp)
        if args.export:
            for candidate in temp.glob('alt-*'):
                (args.export/candidate.name).write_bytes(candidate.read_bytes())
            return
        for f in (ROOT/'stdlib').glob('*.h'):
            if f.name != 'objects.h':
                (temp/f.name).write_bytes(f.read_bytes())
        (temp/'objects.h').write_bytes((temp/'alt-objects.h').read_bytes())
        verify(temp, args.sanitize)
        if not args.sanitize:
            if args.study:
                study(temp, args.save)
            blind(temp, args.save)


if __name__ == '__main__':
    run()
