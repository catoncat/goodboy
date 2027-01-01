"""Compare every decimal digit against Python integers, including wide fallbacks."""
import argparse
import math
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASE = 100000000
SOURCE = r'''
#include "goodboy.h"

static Big read_arg(char kind) {
    U n;
    if (scanf("%u", &n)!=1 || n>5000) fail("bad case length");
    U *v=rc_vector(n,sizeof *v);
    for (U i=0; i<n; ++i)
        if (scanf("%u", v+i)!=1) fail("bad case element");
    return kind=='L' ? (Big){v,n} : big_product(v,n);
}
int main(void) {
    char kind;
    while (scanf(" %c",&kind)==1) {
        Big a=read_arg(kind), b=read_arg(kind);
        Big z=big_mul(a,b), w=big_mul(a,big_inc(b)), sq=big_mul(a,a);
        // Evaluate both operands after the multiplications to test aliasing.
        puts(big_decimal(a));
        puts(big_decimal(b));
        puts(big_decimal(z));
        puts(big_decimal(w));
        puts(big_decimal(sq));
        rc_reset();
    }
}
'''


def cases():
    gen = random.Random(46147505)
    for n in (0, 1, 2, 3, 4, 7, 8, 9, 16, 31, 73, 131, 207, 326, 843, 1029):
        yield 'P', [2**32-1]*n, [1]*n
        yield 'P', [gen.getrandbits(32) for _ in range(n)], [gen.getrandbits(32) or 1 for _ in range(n+1)]
        yield 'P', [2**32-1]*(n//2)+[0]+[1]*(n//2), [2, 3, 5]
    for x in (0, 1, 9, 10, 99, 100, 999, 1000, 9999, 10000, BASE-1):
        yield 'L', [x], [0, 0, 0, 1]
    for n in (1, 2, 3, 4, 5, 7, 8, 31, 46, 47, 48, 49, 50, 55, 63, 64, 65, 71, 73, 77, 97,
              127, 129, 213, 255, 256, 257, 511, 512, 513, 767, 1023, 1024, 1025, 2047, 2048, 2049):
        # Maximal columns force recursive middle products past 64 bits. A run
        # of nines exercises carry chains and the extra limb on increment.
        yield 'L', [BASE-1]*n, [BASE-1]*n
        for m in (max(1,n*2//3), n*2//3+1, n+3, 1):
            yield 'L', [gen.randrange(1, BASE) for _ in range(n)], [gen.randrange(1, BASE) for _ in range(m)]
    for _ in range(120):
        n = gen.randrange(1, 280)
        m = gen.randrange(1, 360)
        yield 'L', [gen.randrange(BASE) for _ in range(n-1)]+[1], [gen.randrange(BASE) for _ in range(m-1)]+[1]


def reference(kind, seq):
    if kind=='P':
        return math.prod(seq)
    return int(''.join(f'{d:08}' for d in reversed(seq)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sanitize', action='store_true')
    args = p.parse_args()
    sys.set_int_max_str_digits(100000)
    data, expected = [], []
    for k, a, b in cases():
        data.append(' '.join(map(str,[k,len(a),*a,len(b),*b])))
        x,y=reference(k,a),reference(k,b)
        expected.extend(map(str, (x,y,x*y,x*(y+1),x*x)))
    with tempfile.TemporaryDirectory(prefix='gb-big41-') as td:
        work = Path(td)
        (work/'check.c').write_text(SOURCE)
        flags=['-O3']
        if args.sanitize:
            flags = ['-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer']
        subprocess.run([os.environ.get('CC','cc'),'-std=c11','-Wall','-Wextra','-Werror', *flags,
                        '-Istdlib','-Iruntime',work/'check.c','stdlib/library.c','stdlib/core.c',
                        '-o',work/'check'],cwd=ROOT,check=True)
        out=subprocess.check_output([work/'check'],input='\n'.join(data)+'\n',text=True,timeout=60)
        for i,(want,got) in enumerate(zip(expected, out.splitlines(),strict=True)):
            if want!=got:
                raise SystemExit(f'difference at case {i//5}, output {i%5}')
    print(f'{len(data)} cases, {len(expected)} decimal strings matched Python, max {max(map(len, expected))} digits')


if __name__=='__main__':
    main()
