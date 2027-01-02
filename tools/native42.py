"""Compare native development builds before and after the link-layout change."""
import argparse
import json
from pathlib import Path
import random
import resource
import shutil
from statistics import median
import subprocess
from tempfile import TemporaryDirectory


def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime


def fixture(root, jobs):
    src = root/'src'
    if jobs:
        shutil.copytree(jobs, src)
        edited = src/'mix.boy'
        original = edited.read_text()
        assert original.count('2654435761') == 1
    else:
        src.mkdir()
        edited = src/'calc.boy'
        edited.touch()
        (src/'main.boy').write_text('fn main() { print(show(amount(127))); }')

    def change(value):
        if jobs:
            edited.write_text(original.replace('2654435761', str(value)))
            x = 13039
            for i in range(137):
                x = ((x ^ (x >> 13))*1597334677) & 0xffffffff
                x = ((x ^ (x >> 15)) + (i ^ value)) & 0xffffffff
            return b'mix 13039 137\n', f'{x:08x}\n'.encode()
        edited.write_text(f'fn amount(q: int) -> int {{ return q * {value} + {value//3}; }}')
        return b'', f'{127*value + value//3}\n'.encode()

    return change, sorted(src.glob('*.boy'))


def trial(root, jobs, tools):
    change, files = fixture(root, jobs)
    rng = random.Random(6413529)
    results = {mode:{name:[] for name in tools} for mode in ('fresh', 'edited')}
    cases = [(mode, name) for mode in results for name in tools]
    for lap in range(17):
        data, expected = change(rng.randrange(1, 2**32))
        rng.shuffle(cases)
        for mode, name in cases:
            target = root/f'{mode}-{name}'
            cache = target.with_suffix('.gbo')
            if mode == 'fresh':
                target.unlink(missing_ok=True)
                cache.unlink(missing_ok=True)
            start = cpu()
            subprocess.run([tools[name],'build',target,*files],check=True,timeout=20)
            used = round((cpu()-start)*1e6)
            got = subprocess.check_output([target],input=data,timeout=5)
            if got != expected:
                raise ValueError((lap,name,got,expected))
            if lap:
                results[mode][name].append(used)
    return results


def summary(readings):
    for case, rows in readings.items():
        print(case, 'CPU microseconds, 16 pairs')
        for mode, costs in rows.items():
            for name, samples in costs.items():
                paired=[a/b for a,b in zip(costs['original'],samples,strict=True)]
                print(f'{mode:7} {name:10} median {median(samples):7.1f}, '
                      f'paired ratio {median(paired):.3f}x, {sum(x>1 for x in paired)}/16 faster')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--original',type=Path)
    p.add_argument('--current',type=Path)
    p.add_argument('--jobs',type=Path)
    action=p.add_mutually_exclusive_group(required=True)
    action.add_argument('--out',type=Path)
    action.add_argument('--read',type=Path)
    args=p.parse_args()
    if args.read:
        results=json.loads(args.read.read_bytes())
    else:
        if not all((args.jobs,args.original,args.current)):
            p.error('supply both compiler paths and a jobs directory')
        tools={'original':args.original.resolve(), 'layout':args.current.resolve()}
        results={}
        for name,jobs in [('cli',None),('jobs',args.jobs)]:
            with TemporaryDirectory(prefix='layout-') as directory:
                results[name]=trial(Path(directory),jobs,tools)
        with args.out.open('x') as out:
            json.dump(results,out,indent=2)
            out.write('\n')
    summary(results)
