"""Reproduce the ARM64 register search for provably exact products.

The old 8x2 core, 15 new tile geometries and two ways of loading the left
operand. Only training data enters this search. Run matrix3.py separately
to measure the final library, including its tail and eligibility policy.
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

ROOT = Path(__file__).resolve().parents[1]
SHAPES = """21x17x22 32x32x32 61x63x75 64x64x64 80x96x80 94x60x122 104x115x120
            128x128x128 113x109x93 32x128x192 192x128x32 144x144x144
            160x160x160 192x192x192""".split()
SIZES = [(8,1),(4,2),(6,2),(8,2),(3,3),(4,3),(5,3),(6,3),
         (2,4),(3,4),(4,4),(5,4),(2,6),(3,6),(2,8)]


def generate():
    program = ['''#define _POSIX_C_SOURCE 200809L
#include "mm.c"
typedef struct { const char *name; void (*fn)(F *,const F *,const F *,U,U,U); } Kernel;
void mm0(F *,const F *,const F *,U,U,U);
''']
    names = ['mm0']
    for m, w in SIZES:
        for pairs in [0, 1]:
            name = f'k{m}x{2*w}x{pairs}'
            names.append(name)
            program.append(f'''#define M {m}
#define W {w}
#define PAIRS {pairs}
#define KERNEL {name}
#include "matrix3_tile.h"
#undef KERNEL
#undef PAIRS
#undef W
#undef M''')
    program.append('static const Kernel kernels[] = {')
    program.extend('{"'+k+'",'+k+'},' for k in names)
    program.append('};')
    harness = (ROOT/'tools/mm_search.c').read_text()
    if harness.count('/ 7919.0') != 1 or harness.count('measure(d,9)') != 1:
        raise RuntimeError('Check the original search harness before reusing it.')
    program.append(harness.replace('/ 7919.0', '/ 4096.0').replace('measure(d,9)', 'measure(d,7)'))
    return '\n'.join(program), names


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save', action='store_true')
    args = parser.parse_args()
    cc = shlex.split(os.getenv('CC', 'cc'))
    flags = ['-std=c11', '-O3', '-ffp-contract=off', '-Wall', '-Wextra',
             '-Werror', '-Istdlib', '-Iruntime', '-Itools']
    flags.extend(shlex.split(os.getenv('MATRIX_FLAGS', '')))
    source, names = generate()
    with TemporaryDirectory(prefix='goodboy-matrix-search-') as temp:
        temp = Path(temp)
        program = temp/'bench.c'
        program.write_text(source)
        subprocess.run([*cc, *flags, '-c', 'stdlib/mm.c', '-Drc_mm=mm0', '-DGOODBOY_MM_NO_FMA',
                        '-o', temp/'base.o'], check=True, cwd=ROOT)
        subprocess.run([*cc, *flags, program, temp/'base.o', '-o', temp/'bench'], check=True, cwd=ROOT)
        raw = subprocess.check_output([temp/'bench', *SHAPES], text=True)
    samples = defaultdict(list)
    for shape, fn, rnd, ns in csv.reader(raw.splitlines()):
        samples[shape, fn].append(float(ns))
    times = {key: median(row) for key, row in samples.items()}
    score = {key: geometric_mean(times[s, 'mm0']/times[s, key] for s in SHAPES) for key in names}
    for name in sorted(names, key=score.get, reverse=True):
        print(f'{name:12} {score[name]:.3f}x')
    if args.save:
        with (ROOT/'evidence/matrix3-train.csv').open('w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['kernel', 'speedup', *[s+'_ns' for s in SHAPES]])
            for key in names:
                writer.writerow([key, f'{score[key]:.5f}', *(times[s, key] for s in SHAPES)])


if __name__ == '__main__':
    run()
