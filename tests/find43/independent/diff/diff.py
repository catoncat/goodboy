#!/usr/bin/env python3
"""Replay checked Goodboy calls in three modes against a small independent oracle."""
import argparse
import itertools
import math
import operator
import os
from pathlib import Path
import random
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import NamedTuple, Callable

MASK = (1 << 32) - 1
DIV = 'division by zero'
SHIFT = 'shift count outside 0..31'


class Case(NamedTuple):
    name: str
    dims: tuple
    body: str
    oracle: Callable

    def source(self, marked=True):
        params = ', '.join(c + ': u32' for c in 'abcd'[:len(self.dims)])
        hint = ' over (' + literals(self.dims) + ')' if marked else ''
        prefix = 'discover ' if marked else ''
        return f'{prefix}fn {self.name}({params}) -> u32{hint} {{\n{self.body}\n}}\n'


def literals(values):
    return ', '.join(f'{x}u' for x in values)


def cases():
    yield Case('shadow', (6, 4), '''
    let x = a + b;
    if a < 2u {
        let x: u32 = x + 9u;
        if b == 0u { let a = x + a; return a; }
    } else if a == 3u {
        let x = b;
        let a = x + 2u;
        if a >= 4u { return a; }
    } else { let x = 0u - x; }
    let z = x * 3u;
    return z - a;''',
        lambda a,b: 2*a+9 if a<2 and b==0 else
        ((b+2)&MASK) if a==3 and ((b+2)&MASK)>=4 else 2*a+3*b)
    yield Case('lazy', (7, 5), '''
    let ok: bool = a == 0u || 24u / a > b && !(b != 0u && a % b == 1u);
    if ok == true { return a + 7u; }
    if false && (a << b) != 0u { return 99u; }
    return b;''',
        lambda a,b: a+7 if a==0 or 24//a>b and not(b and a%b==1) else b)
    yield Case('wrap', (9,), '''
    let x = (a - 1u) * 4294967295u;
    let y = (x + 2147483648u) >> 31u;
    return (x << 1u) ^ y;''',
        lambda a: ((1-a)<<1) ^ (((1-a+2**31)&MASK)>>31))
    yield Case('edge', (1, 3, 2), '''
    if a != 0u || b >= 3u || c >= 2u { return a ^ b ^ c ^ 2147483648u; }
    return 0009u + b * 3u + c;''',
        lambda a,b,c: a^b^c^2**31 if a or b>=3 or c>=2 else 9+b*3+c)
    yield Case('box', (8, 8, 8, 8), '''
    if a >= 8u || b >= 8u || c >= 8u || d >= 8u { return 4294967295u; }
    return a + b * 8u + c * 64u + d * 512u;''',
        lambda *x: MASK if max(x)>=8 else sum(v << (3*i) for i,v in enumerate(x)))
    yield Case('lazyshift', (34,), '''
    if a >= 32u || (1u << a) != 0u { return a; } else { return 1u; }''',
        lambda a: a)
    yield Case('late', (8,), '''
    let t = 9u / (7u - a);
    return 3u;''', lambda a: DIV if a==7 else 3)
    yield Case('badshift', (33,), '    return 4294967295u >> a;',
               lambda a: SHIFT if a>=32 else MASK>>a)
    yield Case('outer', (4,), '''
    if a < 4u { return a + 1u; }
    if a == 4u { return 9u % (a - 4u); }
    return 1u << a;''',
        lambda a: a+1 if a<4 else DIV if a==4 else SHIFT if a>=32 else 1<<a)
    yield Case('lastcorner', (4, 3), '''
    if a == 3u && b >= 2u {
        let a = b - 2u;
        let check = 79u % a;
        return check;
    }
    return a + b;''', lambda a,b: (DIV if b==2 else 79%(b-2)) if a==3 and b>=2 else a+b)
    yield Case('slots', (5, 3), '''
    let x = a + b;
    if b == 1u {
        let x: bool = x > 3u;
        if x { let b = 0u - a; return b; }
        let y = x || a == 2u;
    } else if b == 0u { let a = x; }
    else if a == 0u { let b = x; let x = b * b; }
    else { let x = true; if !x { return 42u; } }
    let y = x * 2u;
    return y + b;''', lambda a,b: -a if b==1 and ((a+b)&MASK)>3 else 2*a+3*b)


OPS = {'+': operator.add, '-': operator.sub, '*': operator.mul, '&': operator.and_,
       '|': operator.or_, '^': operator.xor, '<<': operator.lshift, '>>': operator.rshift,
       '/': operator.floordiv, '%': operator.mod}


def expression(rng, depth):
    """Generate source and an unsigned evaluator together, without using eval()."""
    if not depth:
        k = rng.randrange(4)
        if k < 2:
            return 'ab'[k], lambda a,b: (a,b)[k]
        v = rng.choice([0, 1, 2, 31, 32, 2**31, MASK, rng.getrandbits(32)])
        return f'{v}u', lambda a,b: v
    left, lfn = expression(rng, depth-1)
    right, rfn = expression(rng, rng.randrange(depth))
    op = rng.choice(list(OPS))
    # Avoid Clang's default -Wxor-used-as-pow in the common C backend.
    # The separate xor.boy reproduces that build failure.
    if op == '^' and left in ('2u', '10u'):
        left = f'(0u + {left})'
    if op in ('<<', '>>'):
        right = f'({right} & 31u)'
        rhs = lambda a,b: rfn(a,b) & 31
    elif op in ('/', '%'):
        right = f'({right} | 1u)'
        rhs = lambda a,b: rfn(a,b) | 1
    else:
        rhs = rfn
    return f'({left} {op} {right})', lambda a,b: OPS[op](lfn(a,b),rhs(a,b)) & MASK


def generated(rng, index):
    dims = rng.randint(2,6), rng.randint(2,5)
    left, lf = expression(rng, 3)
    right, rf = expression(rng, 2)
    pivot = rng.randrange(dims[1])
    body = f'''
    let x = {left};
    let flag = a == 0u || b / a <= {pivot}u && (x & 1u) != 0u;
    if flag {{
        let a = x ^ a;
        let x = {right};
        if b != {pivot}u {{ return x + a; }}
    }} else if b == {pivot}u {{
        let x = x + b;
        return x;
    }} else {{ let x = a - b; }}
    let s = {right};
    return x ^ s;'''

    def oracle(a,b):
        x = lf(a,b)
        if a==0 or b//a<=pivot and x&1:
            if b!=pivot:
                return rf(x^a,b)+(x^a)
        elif b==pivot:
            return x+b
        return x^rf(a,b)

    return Case(f'gen{index}', dims, body, oracle)


def points(dims):
    yield from itertools.product(*(range(n) for n in dims))
    out = set()
    for i, n in enumerate(dims):
        for v in (n, n+1, 31, 32, 33, 2**31-1, 2**31, MASK-1, MASK):
            if v >= n:
                for base in (tuple(0 for _ in dims), tuple(d-1 for d in dims)):
                    out.add(base[:i]+(v,)+base[i+1:])
    out.add((MASK,)*len(dims))
    yield from sorted(out)


def module(suite, marked):
    code = ''.join(c.source(marked) for c in suite)
    code += 'fn main() { each row in u32(parse(read_line())) {\n'
    code += ''.join(f'let {v} = u32(parse(read_line()));\n' for v in 'kabcd')
    for i, case in enumerate(suite):
        args = ', '.join('abcd'[:len(case.dims)])
        code += f'if k == {i}u {{ print(show({case.name}({args}))); }}\n'
    return code + '} }\n'


def data(rows):
    return str(len(rows))+'\n'+''.join(
        f'{i}\n'+''.join(f'{v}\n' for v in x+(0,)*(4-len(x))) for i,x,_ in rows)


def run(cmd, wd, stdin=''):
    return subprocess.run(cmd, input=stdin, cwd=wd, text=True, capture_output=True,
                          env=dict(os.environ, TMPDIR=str(wd)), timeout=15)


def check(gb, suite, wd, mode):
    safe, traps, risky = [], [], set()
    sizes = {c.name: math.prod(c.dims) for c in suite}
    inside = 0
    for i, case in enumerate(suite):
        for x in points(case.dims):
            y = case.oracle(*x)
            inner = all(v<n for v,n in zip(x, case.dims))
            inside += inner
            if isinstance(y, str):
                traps.append((i,x,y))
                if inner:
                    risky.add(case.name)
            else:
                safe.append((i,x,y&MASK))
    for marked in (True, False):
        (wd/('marked.boy' if marked else 'plain.boy')).write_text(module(suite,marked))
    payload = data(safe)
    errors = []
    verified, reported_traps = set(), set()
    for name, opts in [('auto', ['--explain']), ('source', ['--discovery=source']), ('plain', [])]:
        binary = wd/name
        src = 'plain.boy' if name=='plain' else 'marked.boy'
        built = run([gb, mode, binary, *opts, src], wd)
        if built.returncode:
            errors.append(f'{name} compile failed ({built.returncode})\n{built.stderr[-1200:]}')
            continue
        if name=='auto':
            for label, body in re.findall(r'^discover (\w+):([\s\S]*?)(?=^discover |\Z)', built.stderr, re.M):
                proof = re.search(r'\bverified (\d+)/(\d+)', body)
                if proof:
                    verified.add(label)
                    if tuple(map(int, proof.groups())) != (sizes.get(label),)*2:
                        errors.append(f'{label}: incomplete verification {proof.group(0)}')
                if 'source: possible trap at ' in body:
                    reported_traps.add(label)
            if verified & risky or not verified:
                errors.append(f'unexpected verification: {sorted(verified & risky)}; total={len(verified)}')
            if reported_traps != risky:
                errors.append(f'trap diagnostics disagree with oracle: {sorted(reported_traps ^ risky)}')
        result = run([binary], wd, payload)
        lines = result.stdout.splitlines()
        for j, (i,x,y) in enumerate(safe):
            got = lines[j] if j<len(lines) else '<missing>'
            if got!=str(y):
                errors.append(witness(name, suite[i], x, y, got, result))
                break
        else:
            if result.returncode or result.stderr or len(lines)!=len(safe):
                errors.append(f'{name} unexpected end: {result.returncode} {result.stderr[:200]} lines={len(lines)}')
        for row in traps:
            i,x,y = row
            result = run([binary], wd, data([row]))
            if (result.returncode,result.stdout,result.stderr)!=(2,'',f'goodboy: {y}\n'):
                errors.append(witness(name, suite[i], x, y, result.stdout[:80], result))
                break
    n = len(safe)+len(traps)
    print(f'{mode}: {len(suite)} functions, {len(verified)} verified, {len(risky)} with in-domain traps; '
          f'{inside} inside + {n-inside} outside, {len(traps)} traps included, 3 modes')
    if verified:
        print('Unverified:', ', '.join(sorted(set(sizes)-verified)) or 'none')
    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    print('PASS')
    return 0


def witness(name, case, x, y, got, result):
    return (f'{name} expected {y}, got {got!r}, exit={result.returncode} {result.stderr[:200]}\n'
            +case.source()+f'fn main() {{ print(show({case.name}({literals(x)}))); }}\n')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('goodboy', type=Path)
    p.add_argument('--release', action='store_true')
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--count', type=int, default=16, help='additional generated functions (0..64)')
    args = p.parse_args()
    if not args.goodboy.is_absolute() or not args.goodboy.is_file():
        p.error('supply an absolute path to goodboy')
    if not 0<=args.count<=64:
        p.error('--count must be in 0..64')
    rng = random.Random(args.seed)
    suite = list(cases())+[generated(rng,i) for i in range(args.count)]
    with TemporaryDirectory(prefix='.diff-', dir=Path.cwd()) as tmp:
        return check(args.goodboy, suite, Path(tmp), 'release' if args.release else 'build')


if __name__=='__main__':
    sys.exit(main())
