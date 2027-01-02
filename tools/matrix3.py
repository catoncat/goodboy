"""Compare the installed product with its unfused variant on one CPU.
Use --save to write raw samples, --sanitize for correctness-only builds.
"""
import argparse
from collections import defaultdict
import csv
import os
from pathlib import Path
import shlex
from statistics import geometric_mean, median
import subprocess
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save', action='store_true')
    parser.add_argument('--sanitize', action='store_true')
    args = parser.parse_args()
    cc = shlex.split(os.getenv('CC', 'cc'))
    flags = ['-std=c11', '-Istdlib', '-Iruntime', '-Wall', '-Wextra', '-Werror',
             '-O3', '-ffp-contract=off', '-fno-math-errno']
    flags.extend(shlex.split(os.getenv('MATRIX_FLAGS', '')))
    if args.sanitize:
        flags += ['-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer']

    def build(*parts):
        subprocess.run([*cc, *flags, *parts], cwd=root, check=True)

    with TemporaryDirectory(prefix='goodboy-mm-') as tmp:
        tmp = Path(tmp)
        normal, base = tmp/'normal.o', tmp/'base.o'
        build('-c', 'stdlib/mm.c', '-o', normal)
        build('-c', 'stdlib/mm.c', '-DGOODBOY_MM_NO_FMA', '-Drc_mm=mm_base', '-o', base)
        build('tests/matrix3.c', normal, '-lm', '-o', tmp/'test')
        subprocess.run([tmp/'test'], check=True)
        if args.sanitize:
            return
        build('tools/matrix3.c', normal, base, '-o', tmp/'bench')
        raw = subprocess.check_output([tmp/'bench'], text=True)
    results = defaultdict(lambda: defaultdict(list))
    for r in csv.DictReader(raw.splitlines()):
        results[r['family']][r['shape']].append(
            (float(r['baseline_ns']) / 1000, float(r['candidate_ns']) / 1000))
    for family, shapes in results.items():
        rows = {s: (median(x for x, y in rr), median(y for x, y in rr))
                for s, rr in shapes.items()}
        ratios = [x/y for x, y in rows.values()]
        x, y = rows['120x120x120']
        print(f'{family:14} {len(shapes)} shapes {geometric_mean(ratios):.3f}x '
              f'(range {min(ratios):.3f} to {max(ratios):.3f})  '
              f'120 cube {x:.2f} -> {y:.2f} us ({x/y:.3f}x)')
    if args.save:
        (root/'evidence').mkdir(exist_ok=True)
        (root/'evidence/matrix3.csv').write_text(raw)


if __name__ == '__main__':
    run()
