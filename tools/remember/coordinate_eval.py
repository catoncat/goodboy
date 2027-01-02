"""Compare integer coordinate certificates, without compiling or timing any application.

Run python3 -B tools/remember/coordinate_eval.py --record to save a new study.
The default --read behavior just prints the recorded summary.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
from statistics import median
from time import process_time_ns

import coordinates as coord
import future
from front import parse
from sealed_case import case as printshop
from stability import FEES, invoice, primitive_rows, variants

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'evidence/memory/coordinate-eval.json'
SEED = 37046219
U32 = 0xffffffff


def examples():
    """Seven in-domain families, then three stress families beyond the DSL's fees."""
    rng = Random(SEED)
    for i in range(10):
        d = 1+i
        def vector(bound):
            return [rng.randrange(1, bound) for _ in range(d)]
        yield 'zero', [[0]*d for _ in range(d)]
        u, v = vector(256), vector(256)
        yield 'rank1', [[a*b for b in v] for a in u]
        yield 'dense', [[rng.randrange(65536) for _ in range(d)] for _ in range(d)]
        yield 'sparse', [[rng.randrange(65536) if rng.randrange(5)==0 else 0
                          for _ in range(d)] for _ in range(d)]
        rows = [[rng.randrange(65536) for _ in range(i+3)] for _ in range(i+3)]
        rows[-1] = rows[0][:]
        for row in rows:
            row[-1] = row[1]
        yield 'repeated', rows
        a, b, c, e = [vector(170) for _ in range(4)]
        yield 'outer2', [[a[t]*b[j]+c[t]*e[j] for j in range(d)] for t in range(d)]
        # Column 2 is 3/2 times column 1. A future response must not be
        # reconstructed with a division on a wrapped runtime counter.
        w = vector(300)+[1]
        yield 'nonintegral', [[x*(2+j) for j in range(d+1)] for x in w]
        yield 'signed', [[rng.randrange(-(1<<31), 1<<31) for _ in range(d)] for _ in range(d)]
        bits = 100+13*i
        yield 'large', [[rng.getrandbits(bits) for _ in range(d)] for _ in range(d)]
        # All row orders force the >2048-bit temporary guard on the first pivot.
        yield 'guard', [[1, 1 << (2050+i)], [1, 1 << (2050+i)]]


def timed(fn, *args):
    start = process_time_ns()
    plan = fn(*args)
    return plan, process_time_ns()-start


def full_contract(source):
    lines = source.splitlines()
    return future.Contract('\n'.join(lines[:1]+['allow append', 'observe total']+lines[1:]))


def columns(plan):
    n = len(plan['add'])
    return dict(add=plan['add'], read=plan['read'],
                project=[[int(i==j) for i in range(n)] for j in plan['kept']])


def grouped(m):
    steps = primitive_rows(m)
    return {name:[[pair[side][i] for pair in steps] for i in range(len(m))]
            for side,name in enumerate(('add','read'))}


def row_times(row, matrix, width):
    out = [0]*width
    for x, values in zip(row, matrix, strict=True):
        if x:
            for j, val in enumerate(values):
                out[j] += x*val
    return out


def check(m, plan):
    """Independently replay both identities and test cumulative u32 wrap."""
    n = len(m)
    read, add = plan['read'], plan['add']
    k = len(add[0])
    assert len(read)==len(add)==n and all(len(r)==k for r in read+add)
    rt = coord.transpose(read)
    for i, a in enumerate(add):
        assert row_times(a, rt, n) == list(m[i])
    if 'project' not in plan:
        return
    p = plan['project']
    assert len(p)==k and all(len(r)==n for r in p)
    pt = coord.transpose(p) if k else [[] for _ in range(n)]
    for i, row in enumerate(m):
        assert row_times(row, pt, k) == list(add[i])
    counts = [(1<<32) + (1<<31) + 7919*i + 5 for i in range(n)]
    wrapped = lambda v: [x & U32 for x in v]
    z = wrapped(row_times(counts,m,n))
    hidden = wrapped(row_times(counts,add,k))
    assert wrapped(row_times(z,pt,k)) == hidden
    assert wrapped(row_times(hidden,rt,n)) == z


def project_groups(m, direct, natural):
    """Test integer recoverability of row-GCD states using the certified natural columns.

    If A = M P^T and M = A R^T, a state D = M X exists over the integers
    exactly when A Y = D has an integer solution. A has ordered pivot rows,
    so solve without rounding. This is stronger than checking D times read.
    """
    if natural is None:
        return 'not_checked'
    a = natural['add']
    k = len(natural['project'])
    g = len(direct['add'][0])
    residual = [row[:] for row in direct['add']]
    weights = []
    prior = -1
    for j in range(k):
        i = next(i for i,row in enumerate(a) if row[j])
        assert i>prior
        prior = i
        pivot = a[i][j]
        if any(x%pivot for x in residual[i]):
            return 'no_integer_map'
        use = [x//pivot for x in residual[i]]
        weights.append(use)
        for r, row in zip(residual,a,strict=True):
            if row[j]:
                for t, x in enumerate(use):
                    r[t] -= x*row[j]
    if any(any(row) for row in residual):
        return 'no_integer_map'
    direct['project'] = [row_times(row,natural['project'],len(m))
                         for row in coord.transpose(weights)] if g else []
    return 'both'


def describe(m, plan, cpu, certificate='both'):
    check(m, plan)
    add, read = plan['add'], plan['read']
    nz = lambda rows: [sum(x!=0 for x in row) for row in rows]
    counts = [x+y for x,y in zip(nz(add), nz(read), strict=True)]
    result = dict(k=len(add[0]), nonzero=sum(counts), add_nz=sum(nz(add)), read_nz=sum(nz(read)),
                  max_per_symbol=max(counts), coefficient_bits=sum(abs(x).bit_length()
                  for table in (add,read) for row in table for x in row),
                  cpu_ns=cpu, certificate=certificate)
    if 'project' in plan:
        result['project_nz'] = sum(nz(plan['project']))
    return result


def printshop_collision():
    """Two symbolic histories show why forward agreement alone is insufficient."""
    m = [row[:60] for row in parse(printshop()[0]).matrix()[:60]]
    g = grouped(m)
    count = 1 << 31
    def repeated(symbol):
        return dict(symbol=symbol, count=count, row_by_tier=list(m[symbol][::20]),
                    total=(count*(count-1)//2*m[symbol][symbol]) & U32,
                    response=[count*x & U32 for x in m[symbol]],
                    gcd_state=[count*x & U32 for x in g['add'][symbol]])
    left, right = repeated(4), repeated(32)
    assert left['total']==right['total'] and left['response']==right['response']
    assert left['gcd_state']!=right['gcd_state']
    return dict(left=left,right=right,
                scope='Append-only, total and length modulo 2^32. Counts are symbolic, no stream allocation.')


def evaluate(name, category, matrix, spec=None, retain=False):
    m = [tuple(r) for r in matrix]
    n = len(m)
    row = dict(name=name, category=category, n=n,
               matrix_sha256=sha256(str(m).encode()).hexdigest(), methods={})
    if retain:
        row['matrix'] = m
    results = row['methods']
    order = list(range(n))
    start = process_time_ns()
    try:
        natural = coord.factor(m, order)
    except OverflowError:
        natural = None
    cost = process_time_ns()-start
    if natural is None:
        results['natural'] = dict(error='temporary integer budget', cpu_ns=cost)
    else:
        coord.proof(m,natural)
        results['natural'] = describe(m,natural,cost)
    best, cost = timed(coord.synthesize, m, 5)
    results['five'] = describe(m,best,cost)
    costs = best['costs']
    assert len(costs)==5 and costs[0]==(None if natural is None else natural['score'])
    if any(costs):
        assert best['score']==min(c for c in costs if c is not None)
    else:
        assert len(best['project']) == n
    results['five'].update(trials=costs, identity_fallback=not any(costs))
    old, cost = timed(future.basis, m, order)
    results['old_columns'] = describe(m,columns(old),cost)
    if spec:
        contract = full_contract(spec)
        assert contract.m == m
        old, cost = timed(future.synth, contract)
        results['old_full'] = describe(m,columns(old),cost)
        results['old_full']['orders'] = len(old['trials'])
    direct, cost = timed(grouped, m)
    certificate = project_groups(m,direct,natural)
    results['row_gcd'] = describe(m,direct,cost,certificate)
    return row


def metrics(data):
    for category in ('invoice', 'shop', 'small'):
        group = [x for x in data['cases'] if x['category']==category]
        print(category, len(group), 'cases')
        print('method       ok/tried  k sum  update nz  read nz  total nz  median CPU us  integer maps')
        for label in ('natural','five','old_columns','old_full','row_gcd'):
            rows = [r['methods'][label] for r in group if label in r['methods']]
            ok = [r for r in rows if 'error' not in r]
            if not rows:
                continue
            total = lambda k: sum(r[k] for r in ok)
            print(f"{label:12} {len(ok):3}/{len(rows):<4} {total('k'):6} {total('add_nz'):10}",
                  f"{total('read_nz'):8} {total('nonzero'):9} {median(r['cpu_ns'] for r in rows)/1e3:14.1f}",
                  f"{sum(r['certificate']=='both' for r in ok):4}/{len(ok)}")
        pairs = [(r['methods']['natural'], r['methods']['five']) for r in group
                 if 'error' not in r['methods']['natural']]
        print('five against natural, common',len(pairs),'k reduced',sum(y['k']<x['k'] for x,y in pairs),
              'nonzero reduced',sum(y['nonzero']<x['nonzero'] for x,y in pairs),
              'nonzero saved',sum(x['nonzero']-y['nonzero'] for x,y in pairs))
        print('identity fallbacks',sum(r['methods']['five']['identity_fallback'] for r in group))
        if category!='small':
            print('case             dimension/total-nonzero by natural, five, old columns, full old, row gcd')
            for r in group:
                def line(k):
                    s = r['methods'].get(k)
                    return f"{s['k']}/{s['nonzero']}" if s else '-'
                print(f"{r['name']:16}",*(f'{line(k):>9}'for k in ('natural','five','old_columns','old_full','row_gcd')))
    print('synthetic families: 10 each; first seven fit ordinary 16-bit tariffs')
    for f in data['families']:
        rows = [r['methods'] for r in data['cases'] if r.get('family')==f]
        print(f'{f:14}', 'five vs old, k smaller/equal/larger',
              *(sum((r['five']['k']>r['old_columns']['k'])-(r['five']['k']<r['old_columns']['k'])==j
                    for r in rows) for j in (-1,0,1)),
              'all orders over budget',sum(r['five']['identity_fallback'] for r in rows),
              'gcd map',dict(Counter(r['row_gcd']['certificate'] for r in rows)))
    collision = data['printshop_collision']
    print('Printshop append only: 2^31 copies of code 4 or code 32 give equal total',
          collision['left']['total'], 'and equal future responses but different row-GCD states.')
    print('Exact identities and wrapped-count checks passed. No application timing.')


def study():
    source = (ROOT/'tests/invoice.intent').read_text()
    rows = [evaluate('original','invoice',invoice(FEES),source)]
    rows += [evaluate(tag,'invoice',m) for tag,m in variants()]
    source, fee, _, _ = printshop()
    spec = parse(source)
    padded = spec.matrix()
    assert spec.size == 60 and all(padded[i][j]==fee(i%60,j%60) for i in range(64) for j in range(64))
    rows += [evaluate('printshop60','shop',[r[:60] for r in padded[:60]],source),
             evaluate('printshop64','shop',padded)]
    families = Counter()
    for name,m in examples():
        families[name] += 1
        r = evaluate(name+'-'+str(families[name]),'small',m,retain=True)
        r['family'] = name
        rows.append(r)
    assert len(rows)==113 and len(families)==10 and set(families.values())=={10}
    paths = [Path(__file__).resolve(), ROOT/'tools/remember/coordinates.py',
             ROOT/'tools/remember/stability.py', ROOT/'tools/intent42/future.py',
             ROOT/'tools/intent42/front.py', ROOT/'tools/intent42/sealed_case.py',
             ROOT/'tests/invoice.intent']
    return dict(seed=SEED, families=list(families), cases=rows, printshop_collision=printshop_collision(),
                sources={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in paths},
                notes=['CPU time per plan from process_time_ns, once in one process. No application timings.',
                       'Natural factor and row gcd exclude proof. Five and old column functions include their inbuilt proof. Independent audits excluded.',
                       'nonzero counts both integer add and read coefficients, not actual dynamic loads or generated instructions.',
                       'row_gcd always verified for forward evaluation. no_integer_map excludes a linear integer projection, not every modular or nonlinear recovery.',
                       'small signed, large and guard are stress inputs outside the tariff language. Identity is the fallback if all five orders exceed the cap.'])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record',action='store_true')
    parser.add_argument('--read',action='store_true')
    args = parser.parse_args()
    if args.record and args.read: parser.error('choose at most one mode')
    if not __debug__: raise SystemExit('keep assertions enabled')
    os.nice(max(0,15-os.nice(0)))
    if args.record:
        result = study()
        OUT.write_text(json.dumps(result,separators=(',',':'))+'\n')
    else:
        result = json.loads(OUT.read_bytes())
    metrics(result)
