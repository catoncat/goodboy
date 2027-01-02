"""Exercise the real .boy matrix job over pipes, with/without exact-product fusion.
Use a prebuilt Goodboy compiler and only temporary build outputs.
"""
import argparse
import csv
import os
from pathlib import Path
import random
import shlex
from statistics import median
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]


def paired(programs, rng, n, reps, order):
    lines = [f'matrix {rng.getrandbits(32)} {n}\n'.encode() for _ in range(reps)]
    answers, times = [], [0, 0]
    for side in (order, 1-order):
        app = programs[side]
        start = perf_counter_ns()
        out = []
        for line in lines:
            app.stdin.write(line)
            app.stdin.flush()
            response = app.stdout.readline()
            if len(response) != 9:
                raise RuntimeError(f'{line!r}: invalid answer {response!r}')
            out.append(response)
        times[side] = (perf_counter_ns() - start) / reps / 1000
        answers.append(out)
    if answers[0] != answers[1]:
        raise RuntimeError(f'matrix results differ at n={n}')
    return times


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save', action='store_true')
    args = parser.parse_args()
    rng = random.Random(27182035)
    cc = shlex.split(os.getenv('CC', 'cc'))
    flags = ['-std=c11', '-Istdlib', '-Iruntime', '-O3', '-ffp-contract=off']
    flags.extend(shlex.split(os.getenv('MATRIX_FLAGS', '')))
    jobs = ROOT/'fighters/goodboy/jobs'
    with TemporaryDirectory(prefix='goodboy-matrix-job-') as temp:
        temp = Path(temp)
        with (temp/'module.c').open('wb') as module:
            subprocess.run([os.getenv('GOODBOY', 'build/goodboy'), 'emit',
                            jobs/'aux.boy', jobs/'matrix.boy'], cwd=ROOT, stdout=module, check=True)
        apps = []
        try:
            for label, opts in [('base', ['-DGOODBOY_MM_NO_FMA']), ('candidate', [])]:
                exe = temp/label
                subprocess.run([*cc, *flags, *opts, temp/'module.c', 'stdlib/core.c',
                                'stdlib/driver.c', 'stdlib/mm.c', '-o', exe], cwd=ROOT, check=True)
                subprocess.run([exe, '--test', ROOT/'fighters/goodboy/tests/matrix.boy'], check=True)
                apps.append(subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE))
            for n in [0, 1, 7, 8, 31, 32, 35, 36, 40, 67, 81, 95, 122, 145]:
                paired(apps, rng, n, 4, 0)
            batches = [paired(apps, rng, 120, 112, r % 2) for r in range(14)]
        finally:
            for app in apps:
                app.stdin.close()
                app.stdout.close()
                if app.wait():
                    raise RuntimeError('matrix program failed')
    before, after = (median(t) for t in zip(*batches))
    wins = sum(a > b for a, b in batches)
    print(f'120 cube, 14 x 112 requests: {before:.3f} -> {after:.3f} us, '
          f'{before/after:.3f}x ({wins}/14 faster)')
    if args.save:
        with (ROOT/'evidence/matrix3-job.csv').open('w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['round', 'baseline_us', 'candidate_us'])
            writer.writerows((r, f'{x:.3f}', f'{y:.3f}') for r, (x, y) in enumerate(batches))


if __name__ == '__main__':
    run()
