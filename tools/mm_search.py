"""Offline ARM64 register tile search. C11, no contraction, one CPU.

Run from the repository root with python3 tools/mm_search.py. Add --save to
replace evidence/mm-m4.csv. This driver never rewrites the installed library.
The first family spells out every output register in an M by N tile. The
second uses a short fixed-height strip of 2 columns and tests loading one or
two consecutive left coefficients at a time. Independent sums stay in k order.
"""
from collections import defaultdict
import csv
import os
from pathlib import Path
from statistics import geometric_mean, median
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
TRAIN = '8x8x8 23x33x6 61x65x71 64x64x64 88x96x80 96x96x96 112x104x128 128x128x128 177x81x63 32x144x192 192x144x32'.split()
TEST = '3x5x13 13x9x11 47x31x79 73x131x99 80x80x80 127x129x131 160x128x48 48x128x160 120x120x120'.split()
BASE = """static void plain(F *restrict out, const F *left, const F *right, U rows, U inner, U cols) {
    for (U y = 0; y < rows; ++y) {
        F *row = out + (size_t)y * cols;
        for (U j = 0; j < cols; ++j) row[j] = 0;
        for (U k = 0; k < inner; ++k) {
            const F *b = right + (size_t)k * cols;
            F a = left[(size_t)y * inner + k];
            for (U j = 0; j < cols; ++j) row[j] += a * b[j];
        }
    }
}
"""

def tile(m, n):
    c = [f'static void block{m}x{n}(F *restrict out, const F *left, const F *right, U rows, U inner, U cols) {{',
         f'    U my = rows - rows % {m}, nx = cols - cols % {n};',
         f'    for (U y = 0; y < my; y += {m}) {{',
         f'        for (U x = 0; x < nx; x += {n}) {{']
    def indices():
        return ((y,x) for y in range(m) for x in range(n//2))
    for y,x in indices():
        c.append(f'            float64x2_t c{y}_{x} = vdupq_n_f64(0);')
    c += ['            for (U k = 0; k < inner; ++k) {',
          '                const F *b = right + (size_t)k * cols + x;']
    for x in range(n//2):
        c.append(f'                float64x2_t b{x} = vld1q_f64(b + {x*2});')
    for y in range(m):
        c.append(f'                F a{y} = left[(size_t)(y + {y}) * inner + k];')
        for x in range(n//2):
            c.append(f'                c{y}_{x} = vaddq_f64(c{y}_{x}, vmulq_n_f64(b{x}, a{y}));')
    c.append('            }')
    for y,x in indices():
        c.append(f'            vst1q_f64(out + (size_t)(y + {y}) * cols + x + {2*x}, c{y}_{x});')
    c.append('        }\n    }')
    c.append('''    if (nx != cols) {
        for (U y = 0; y < my; ++y) {
            F *row = out + (size_t)y * cols;
            for (U x = nx; x < cols; ++x) row[x] = 0;
            for (U k = 0; k < inner; ++k) {
                F a = left[(size_t)y * inner + k];
                const F *b = right + (size_t)k * cols;
                for (U x = nx; x < cols; ++x) row[x] += a * b[x];
            }
        }
    }
    if (my != rows) plain(out + (size_t)my*cols, left + (size_t)my*inner, right, rows-my, inner, cols);
}''')
    return '\n'.join(c)

def stripe(m, pairs):
    name = f'strip{m}x{pairs}'
    loop = """        U k = 0;
        for (; inner - k >= 2; k += 2) {
            const F *p = right + (size_t)k * cols + x;
            float64x2_t b = vld1q_f64(p), c = vld1q_f64(p + cols);
            for (U i = 0; i < M; ++i) {
                float64x2_t a = vld1q_f64(left + (size_t)(y+i) * inner + k);
                acc[i] = vaddq_f64(acc[i], vmulq_laneq_f64(b, a, 0));
                acc[i] = vaddq_f64(acc[i], vmulq_laneq_f64(c, a, 1));
            }
        }
        if (k < inner) {""" if pairs else """        for (U k = 0; k < inner; ++k) {"""
    return f"""static void {name}(F *restrict out, const F *left, const F *right, U rows, U inner, U cols) {{
    enum {{ M = {m} }};
    U height = rows - rows % M;
    for (U y = 0; y < height; y += M) for (U x = 0; cols - x >= 2; x += 2) {{
        float64x2_t acc[M] = {{0}};
{loop}
            float64x2_t b = vld1q_f64(right + (size_t)k * cols + x);
            for (U i = 0; i < M; ++i)
                acc[i] = vaddq_f64(acc[i], vmulq_n_f64(b, left[(size_t)(y+i) * inner + k]));
        }}
        for (U i = 0; i < M; ++i)
            vst1q_f64(out + (size_t)(y+i) * cols + x, acc[i]);
    }}
    if (cols & 1) for (U y = 0; y < height; ++y) {{
        F sum = 0;
        for (U k = 0; k < inner; ++k)
            sum += left[(size_t)y * inner + k] * right[(size_t)k * cols + cols - 1];
        out[(size_t)y * cols + cols - 1] = sum;
    }}
    if (rows != height)
        plain(out + (size_t)height * cols, left + (size_t)height * inner, right, rows-height, inner, cols);
}}"""

def benchmark(src, candidates, shapes):
    code = '''#define _POSIX_C_SOURCE 200809L
#include "goodboy.h"
#include <arm_neon.h>
typedef struct { const char *name; void (*fn)(F *,const F *,const F *,U,U,U); } Kernel;
''' + BASE + src + '\nstatic const Kernel kernels[] = {\n'
    code += ',\n'.join('{"'+x+'",'+x+'}' for x in ['plain',*candidates])
    code += '\n};\n#include "mm_search.c"\n'
    with TemporaryDirectory(prefix='rc-mm-') as temp:
        exe = Path(temp)/'bench'
        subprocess.run([os.getenv('CC','cc'),'-std=c11','-O3','-ffp-contract=off','-Wall','-Wextra','-Werror',
                        '-Istdlib','-Iruntime','-Itools','-x','c','-','-o',exe],
                       input=code,text=True,check=True,cwd=ROOT)
        raw = subprocess.check_output([exe,*shapes],text=True)
    rows = defaultdict(lambda: defaultdict(list))
    for s, fn, rep, ns in csv.reader(raw.splitlines()):
        rows[s][fn].append(float(ns))
    return {s:{fn:median(v) for fn,v in fs.items()} for s,fs in rows.items()}, raw

if __name__ == '__main__':
    opts = [(m,n) for m in [1,2,3,4,5,6,8] for n in [2,4,6,8,10,12,16,24] if 6 <= m*n//2 <= 24]
    names = [f'block{m}x{n}' for m,n in opts]
    strips = [(m,i) for m in (3,4,5,6,7,8,10,12,16) for i in range(2)]
    names += [f'strip{m}x{i}' for m,i in strips]
    source = '\n'.join([tile(*o) for o in opts] + [stripe(*o) for o in strips])
    data, raw = benchmark(source, names, TRAIN)
    def score(fn):
        return geometric_mean(row['plain']/row[fn] for row in data.values())
    fixed = max((n for n in names if n.startswith('block')),key=score)
    learned = max((n for n in names if n.startswith('strip')),key=score)
    print('train kernels:',len(names),'best explicit:',fixed,score(fixed),'best compact:',learned,score(learned))
    for label in sorted(names,key=score,reverse=True)[:10]:
        print(label,round(score(label),4))
    # Hold-out shapes are only run after the full search. The final kernel
    # is the installed library itself, to catch differences after compression.
    i = names.index(fixed)
    j = names.index(learned)-len(opts)
    chosen = '\n'.join([tile(*opts[i]),stripe(*strips[j]),(ROOT/'stdlib/mm.c').read_text()])
    test, samples = benchmark(chosen, [fixed, learned, 'rc_mm'], TEST)
    print('shape             baseline   fixed    compact   installed    installed/base speedup')
    for shape, row in test.items():
        vals = [row[name]/1000 for name in ('plain',fixed,learned,'rc_mm')]
        print(f'{shape:18}',*(f'{v:8.3f}' for v in vals),f'{row["plain"]/row["rc_mm"]:8.3f}')
    for name in (fixed,learned,'rc_mm'):
        print('test',name,round(geometric_mean(row['plain']/row[name] for row in test.values()),4))
    if '--save' in sys.argv:
        path = ROOT/'evidence/mm-m4.csv'
        path.parent.mkdir(exist_ok=True)
        path.write_text('split,shape,kernel,round,ns\n' +
            ''.join('train,' + r + '\n' for r in raw.splitlines()) +
            ''.join('test,' + r + '\n' for r in samples.splitlines()))
