#!/usr/bin/env python3
"""Check masked-rank proofs and observable state against an independent oracle."""
import argparse
from pathlib import Path
import re
from subprocess import run
from tempfile import TemporaryDirectory

U32 = (1 << 32) - 1
# bits, increment, reverse equal keys, literal mask, state is also the bound
ACCEPT = [(1, U32, False, False, False), (5, 9, True, False, False),
          (12, 123456789, False, True, False), (31, U32, False, False, False),
          (7, 9, True, True, True)]

FALLBACK = [
    'x=(x+9u)&13u; yield x;',
    'x=(x+9u)&n; yield x;',
    'x=(x+i)&31u; yield x;',
    'x=(x+9u)&31u; yield x+1u;',
    'x=(x+note(a,9u))&31u; yield x;',
    'x=(x+9u)&31u; yield note(a,x);',
    'x=(x+9u)&31u; a[0u]=x; yield x;',
    'a[0u]=(alias[0u]+9u)&31u; yield a[0u];',
    'var x=5u; x=(x+9u)&31u; yield x;',
    'x=(x+9u)&((1u<<n)-1u); yield x;',
    'x=(x+9u)&((1u<<0u)-1u); yield x;',
    'x=(x+9u)&4294967295u; yield x;',
    'x=((x+9u)&31u)+1u; yield x;',
]

# Upper bounds alone must never prove the exact mask, shift, or shifted one.
EXTRA = [
    'x=(x+9u)&upper; yield x;',
    'x=(x+9u)&((1u<<shift)-1u); yield x;',
    'x=(x+9u)&((one<<5u)-1u); yield x;',
    'x=(x+9u)&(note(a,31u)&31u); yield x;',
    'x=(x+9u)&((1u<<note(a,5u))-1u); yield x;',
    'x=(x+9u)&31u; n=n+1u; yield x;',
]

BAD = [
    ('rank k,r by x in n { x=(x+9u)&31u; yield x; }', 'assignment requires a mutable binding'),
    ('rank k,r by i in n { x=(x+9u)&((1u<<32u)-1u); yield x; }', 'shift count outside 0..31'),
]


def program():
    yield 'fn note(a:[u32],v:u32)->u32 {a[0u]=a[0u]+1u; return v;}'
    for j, (bits, add, rev, literal, same) in enumerate(ACCEPT):
        mask = f'{(1 << bits)-1}u' if literal else f'((1u << {bits}u)-1u)'
        yield f'''job m{j}(x:u32,n:u32,q:u32)->u32 {{
            rank k,r {'reverse' if rev else ''} by i in {'x' if same else 'n'} {{
                x=(x+{add}u)&{mask}; yield x;
            }}
            if q<len(k) {{ return k[q]; }}
            if q<len(k)*2u {{ return r[q-len(k)]; }}
            return x;
        }}'''
    for j, body in enumerate(FALLBACK + EXTRA):
        yield f'''job f{j}(x:u32,n:u32,q:u32)->u32 {{
            let a=new u32[1u]; let alias=a;
            let upper=n&31u; let shift=n%32u; let one=n&1u;
            rank k,r by i in n {{ {body} }}
            if q==0u {{ return x; }}
            if q==1u {{ return alias[0u]; }}
            if q==2u {{ return n; }}
            if q==3u {{ return len(k); }}
            return k[q-4u];
        }}'''


def positive_queries():
    for j, (bits, add, rev, _, same) in enumerate(ACCEPT):
        for n in (0, 1, 2, 3, 4, 17, 33, 255, 256, 257, 4099):
            for seed in ([n] if same else [0, 0xDEADBEEF, U32]):
                x, keys = seed, []
                for _ in range(n):
                    x = (x + add) & ((1 << bits) - 1)
                    keys.append(x)
                # 'reverse' changes only the input order of tied indices.
                indices = range(n - 1, -1, -1) if rev else range(n)
                ids = sorted(indices, key=keys.__getitem__)
                answers = keys + ids + [x]
                views = range(2*n+1) if n <= 33 else (0, n//2, n-1, n, 2*n-1, 2*n)
                for q in views:
                    yield f'm{j} {seed} {n} {q}', answers[q]


def fallback_queries():
    for j in range(len(FALLBACK) + len(EXTRA)):
        for count in (0, 1, 2, 6, 17, 31):
            for seed in (0, U32):
                x, a, n, keys = seed, 0, count, []
                for i in range(count):
                    masks = {0: 13, 1: n, 9: (1 << n)-1, 10: 0, 11: U32,
                             13: n & 31, 14: (1 << (n % 32))-1, 15: ((n & 1) << 5)-1}
                    if j == 7:
                        a = (a + 9) & 31
                        keys.append(a)
                        continue
                    if j == 8:
                        keys.append(14)
                        continue
                    x = (x + (i if j == 2 else 9)) & masks.get(j, 31) & U32
                    if j in (4, 5, 16, 17):
                        a += 1
                    if j == 6:
                        a = x
                    if j == 12:
                        x += 1
                    if j == 18:
                        n += 1
                    keys.append(x + (j == 3))
                for q, value in enumerate([x, a, n, count] + keys):
                    yield f'f{j} {seed} {count} {q}', value


def invoke(args, data='', failure=None):
    p = run(args, input=data, text=True, capture_output=True, timeout=45)
    if failure is None and p.returncode == 0:
        return p.stdout
    if failure is not None and p.returncode > 0 and failure in p.stderr:
        return
    raise SystemExit(f'{args[1:]}: expected {failure!r}, exit {p.returncode}, {p.stderr[:500]}')


def verify(cc, work):
    src, app = work/'test.boy', work/'test'
    for body, why in BAD:
        src.write_text('job broken(x:u32,n:u32)->u32 {' + body + 'return x;}')
        invoke([cc, 'emit', src], failure=why)
    src.write_text('\n'.join(program()))
    emitted = invoke([cc, 'emit', src])
    paths = re.findall(r'RC_PROVEN_(AFFINE|RANK_WITH)\(', emitted)
    wanted = ['AFFINE']*len(ACCEPT) + ['RANK_WITH']*(len(FALLBACK)+len(EXTRA))
    if paths != wanted:
        raise SystemExit(f'wrong lowering in declaration order: {paths!r} vs {wanted!r}')
    print(f'Lowering: {len(ACCEPT)} accepted, {len(FALLBACK)} original and {len(EXTRA)} '
          f'additional fallbacks, {len(BAD)} frontend diagnostics passed')
    invoke([cc, 'build', app, src])
    for name, queries in [('masked', positive_queries()), ('fallback', fallback_queries())]:
        cases = list(queries)
        got = invoke([app], ''.join(line + '\n' for line, _ in cases)).splitlines()
        if len(got) != len(cases):
            raise SystemExit(f'{name}: expected {len(cases)} answers, got {len(got)}')
        for (line, answer), actual in zip(cases, got):
            if actual != f'{answer:08x}':
                raise SystemExit(f'{line}: expected {answer:08x}, got {actual}')
        print(f'{name}: {len(cases)} independent Python answers matched')
    invoke([app], 'f9 1 32 0\n', failure='shift count')
    print('Invalid dynamic shift trapped on the general path')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler', type=Path, help='Goodboy executable with the candidate frontend')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='goodboy-mag-legality-') as temp:
        verify(args.compiler.resolve(), Path(temp))
