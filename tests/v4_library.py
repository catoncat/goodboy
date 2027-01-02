"""Typed library clients, bad handles, and optional independent arena checks."""
import argparse
from pathlib import Path
import random
import runpy
import subprocess
import tempfile
from api_library import exercise

ROOT = Path(__file__).resolve().parents[1]
JOBS = ('base64', 'bigint', 'csv', 'dates', 'digest', 'files', 'squeeze')

def arena(cc, tmp, upstream):
    oracle = runpy.run_path(str(upstream/'engine/oracle.py'))
    rng = random.Random(0x44E3502)
    ranges = {'squeeze': [(n,) for n in (31, 32, 33, 257, 4097, 17531)],
              'bigint': [(n, 3) for n in (0, 1, 7, 8, 9, 13, 31, 134)],
              'digest': [(n, 11) for n in (0, 1, 7, 8, 9, 31, 56, 65, 4001)],
              'base64': [(n,) for n in range(13)]}
    asks = [f'{job} {rng.getrandbits(32)} ' + ' '.join(map(str, params)) for job in JOBS
            for params in ranges.get(job, [(n,) for n in (0, 1, 3, 12, 43, 137)])]
    for size in ('squeeze 100000', 'bigint 200 40', 'digest 400000 2000'):
        job, args = size.split(' ', 1)
        asks.extend(f'{job} {2774813107+7919*j} {args}' for j in range(24))
    fighter = ROOT/'fighters/goodboy'
    for changed in (False, True):
        files = [fighter/('changes' if changed and job=='csv' else 'jobs')/(job+'.boy')
                 for job in ('aux', *JOBS)]
        rows = [q for q in asks if q.startswith('csv ')] if changed else asks
        ref = oracle['changed' if changed else 'answer']
        expected = [ref(q) for q in rows]
        app = tmp/'arena'
        for mode in ('build', 'release'):
            subprocess.run([cc, mode, app, *files], check=True, timeout=60)
            out = subprocess.check_output([app], input='\n'.join(rows)+'\n', text=True, timeout=30)
            for question, got, want in zip(rows, out.splitlines(), expected, strict=True):
                if got != want:
                    raise AssertionError((question,got,want))
            print(f'{mode}: {len(rows)} {"changed CSV" if changed else "library job"} answers match')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler', nargs='?', type=Path, default=ROOT/'build/goodboy')
    parser.add_argument('--arena', type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='goodboy-library-') as tmp:
        exercise(args.compiler.resolve(), Path(tmp))
        if args.arena:
            arena(args.compiler.resolve(), Path(tmp), args.arena.resolve())
