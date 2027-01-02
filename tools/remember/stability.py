"""Counterexamples and independent integer constructions for the original pair experiments.

No program builds or execution benchmarks. Use python3 -B tools/remember/stability.py.
"""
from collections import Counter
from hashlib import sha256
from math import gcd
from pathlib import Path
from statistics import median
import argparse
import json
import os
import sys


ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / 'evidence/v42'
FEES = (40, 9, 30, 9, 36)
NAMES = ('filing', 'replay', 'upgrade', 'legacy', 'customs')
DOMAIN = range(64)


def invoice(fees):
    filing, replay, upgrade, legacy, customs = fees

    def fee(a, b):
        s, t = 1 + (a >> 4), 1 + (b >> 4)
        change = (b & 3) - (a & 3)
        cross = (a & 12) != (b & 12)
        return (filing + replay*s*t + upgrade*s*max(change, 0)
                + legacy*t*max(-change, 0) + customs*(s+t)*cross)

    return [tuple(fee(a, b) for b in DOMAIN) for a in DOMAIN]


def changes():
    for i, name in enumerate(NAMES):
        for delta in (-1, 1):
            fees = list(FEES)
            fees[i] += delta
            yield f'{name}{delta:+d}', tuple(fees)


def variants():
    """Yield the ten single-fee perturbations as (label, list of 64 tuples)."""
    for label, fees in changes():
        yield label, invoice(fees)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def matrix_digest(m):
    # Same canonical bytes as show(charge(a,b)) with a line per pair.
    return sha256(''.join(f'{x}\n' for row in m for x in row).encode()).hexdigest()


def outer_steps(fees):
    """Eight home-region features plus six one-sided revision features."""
    filing, replay, upgrade, legacy, customs = fees
    x = [i for i in DOMAIN]
    level = [i//16+1 for i in x]
    revision = [i%4 for i in x]
    region = [i//4%4 for i in x]
    result = []
    for c in range(4):
        result.append(([int(i == c) for i in region],
                       [filing + customs*level[b]*(region[b] != c) for b in x]))
        result.append(([level[a]*(region[a] == c) for a in x],
                       [replay*level[b] + customs*(region[b] != c) for b in x]))
    for r in range(3):
        result.append(([level[a]*(revision[a] == r) for a in x],
                       [upgrade*max(j-r, 0) for j in revision]))
    for r in range(1, 4):
        result.append(([int(i == r) for i in revision],
                       [legacy*level[b]*max(r-revision[b], 0) for b in x]))
    return [(tuple(u), tuple(v)) for u, v in result]


def verify(m, steps, modular=False):
    assert len(m) == 64 and all(len(row) == 64 for row in m)
    assert all(len(u) == len(v) == 64 for u, v in steps)
    for i, row in enumerate(m):
        for j, expected in enumerate(row):
            value = sum(u[i]*v[j] for u, v in steps)
            if modular:
                value &= 0xffffffff
            if value != expected:
                raise ValueError((i, j, value, expected))
    return 4096


def determinant(matrix, ids):
    """Exact fraction-free elimination on a small, fixed minor."""
    a = [[matrix[i][j] for j in ids] for i in ids]
    size = len(ids)
    sign = den = 1
    for k in range(size-1):
        r = next((j for j in range(k, size) if a[j][k]), None)
        if r is None:
            return 0
        if k != r:
            a[k], a[r] = a[r], a[k]
            sign = -sign
        for i in range(k+1, size):
            for j in range(k+1, size):
                a[i][j], rem = divmod(a[k][k]*a[i][j]-a[i][k]*a[k][j], den)
                assert rem == 0
        den = a[k][k]
    return sign*a[-1][-1]


def primitive_rows(m):
    """Exact baseline for nonnegative integer tables. No proposal or calibration."""
    groups = {}
    for i, row in enumerate(m):
        scale = gcd(*row)
        if not scale:
            continue
        key = tuple(x//scale for x in row)
        groups.setdefault(key, [0]*len(m))[i] = scale
    return [(tuple(coeff), key) for key, coeff in groups.items()]


def ordered(steps, axis=0):
    return sorted((tuple(v), tuple(u)) if axis else (tuple(u), tuple(v)) for u, v in steps)


def trace(rec, archive=None):
    assert len(rec['attempts']) == 144
    if archive is not None:
        for key in ('attempts', 'first', 'solutions', 'best'):
            assert digest(rec[key]) == digest(archive[key]), key
    return dict(proposals=len(rec['attempts']), attempts_sha256=digest(rec['attempts']),
                matched_archive=archive is not None, first=rec['first'], solutions=rec['solutions'])


def scalar(m, seed, guided, saved=None):
    rec = discover.synthesize(m, seed, guided)
    result = trace(rec, saved)
    for b in rec['best']:
        verify(m, b['steps'], modular=True)
    result.update(widths=[b['width'] for b in rec['best']],
                  static_costs=[b['cost'] for b in rec['best']],
                  zero_residual=[i+1 for i,r in enumerate(rec['attempts'])
                                 if r['used'] and r['unsolved'][2] == 0],
                  selected=[i+1 for i, r in enumerate(rec['attempts']) if r['used']],
                  verified_candidates=len(rec['best']))
    return result


def invoice_study():
    frozen = read('mystery')
    engine_seed = int(discover.dig(RAW/'discover.py')[:16], 16)
    assert engine_seed == frozen['seed'] and frozen['engine'] == discover.dig(RAW/'discover.py')
    source, fee, _ = mystery.task(engine_seed)
    original = invoice(FEES)
    assert source == frozen['pair'] and original == discover.compute_oracle(fee)
    intent = read('intent-freeze')['apps']['invoice']
    assert parse(intent['source']).matrix() == original
    old_seed = int(matrix_digest(original)[:16], 16)
    minor = [i+s for s in (0, 16) for i in (0, 1, 2, 3, 4, 8, 12)]
    all_cases = [('original', FEES), *changes()]
    cases = {}
    for label, fees in all_cases:
        m = invoice(fees)
        steps = outer_steps(fees)
        matrix_sha = matrix_digest(m)
        direct = dict(terms=len(steps), checked=verify(m, steps), coefficients_sha256=digest(steps),
                      static_cost=discover.cost(steps), minor_determinant=determinant(m, minor))
        assert direct['terms'] == 14 and direct['minor_determinant']
        row = cases[label] = dict(fees=fees, response_sha256=matrix_sha, direct=direct, by_seed={})
        seeds = dict(engine=engine_seed, response=int(matrix_sha[:16], 16), held=old_seed)
        for rule, seed in seeds.items():
            # The held control changes the tariff but keeps the original response seed.
            if label == 'original' and rule == 'held':
                row['by_seed'][rule] = row['by_seed']['response']
                continue
            results = row['by_seed'][rule] = dict(seed=seed)
            for algo in ('random', 'guided'):
                archived = None
                if label == 'original':
                    if rule == 'engine':
                        archived = frozen['search'][algo]
                    elif algo == 'guided':
                        archived = intent['builds']['intent']['search']['scalar']
                results[algo] = scalar(m, seed, algo == 'guided', archived)
    summary = {}
    for rule in ('engine', 'response', 'held'):
        summary[rule] = {}
        for algo in ('random', 'guided'):
            rows = [v['by_seed'][rule][algo] for k, v in cases.items() if k != 'original']
            widths = [x['widths'][0] if x['widths'] else 'miss' for x in rows]
            summary[rule][algo] = {str(k):v for k,v in Counter(widths).items()}
    return dict(minor_ids=minor, cases=cases, perturbations=summary)


def printshop():
    app = read('intent-blind')['apps']['sealed']
    source, fee, _, _ = sealed_case.case()
    assert source == app['source']
    spec = parse(source)
    m = spec.matrix()
    assert spec.size == 60
    assert all(m[a][b] == fee(a%60, b%60) for a in DOMAIN for b in DOMAIN)
    job = app['builds']['intent']
    assert job['choice'] == 'sparse'
    sparse = job['search']['sparse']
    winner = sparse['best'][0]
    expected = ordered(winner['steps'], winner['axis'])
    steps = primitive_rows(m)
    assert ordered(steps) == expected
    checks = verify(m, steps)
    # Three tiers per press. The selected records have the same two-minute duration.
    ids = [20*tier + press for tier in range(3) for press in range(4)]
    det = determinant(m, ids)
    assert det and len(steps) == len(ids) == 12
    assert all(sum(u[i] != 0 for u, _ in steps) == 1 for i in DOMAIN)
    actual_text = job['programs']['sparse']['text']
    saved_source = reinvent.emit(winner).replace('if x >= 64u', 'if x >= 60u')
    assert actual_text == saved_source
    assert discover.sha(actual_text.encode()) == job['programs']['sparse']['source']
    seed = int(matrix_digest(m)[:16], 16)
    searches = {}
    for name in ('random', 'guided'):
        result = reinvent.search(m, seed, name == 'guided')
        desc = searches[name] = trace(result, sparse if name == 'guided' else None)
        desc['candidates'] = []
        for sol in result['best']:
            terms = ordered(sol['steps'], sol['axis'])
            desc['candidates'].append(dict(width=sol['width'], axis=sol['axis'],
                touches=sol['touches'], checked=verify(m, terms),
                same_factors_as_winner=terms == expected, factors_sha256=digest(terms)))
    base, chosen = (app['runs'][k] for k in ('hist', 'intent'))
    ratios = [a['cpu_us']/b['cpu_us'] for a, b in zip(base, chosen, strict=True)]
    return dict(records=spec.size, padded=64, response_sha256=matrix_digest(m),
                seed=seed, minor_ids=ids, minor_determinant=det,
                direct=dict(terms=len(steps), checked=checks, touches=1,
                    same_factors_as_winner=True, factors_sha256=digest(ordered(steps))),
                searches=searches, archived=dict(choice=job['choice'],
                    winner_sha256=job['programs']['sparse']['source'],
                    factors_sha256=digest(expected), rounds=len(ratios),
                    paired_median=median(ratios), wins=sum(x>1 for x in ratios),
                    hist_cpu_us=median(r['cpu_us'] for r in base),
                    intent_cpu_us=median(r['cpu_us'] for r in chosen)))


def read(name):
    return json.loads((ARCHIVE / (name + '.json')).read_bytes())


def report(data):
    study = data['invoice']
    print('Scalar search: original tariff and ten signed one-fee changes')
    print('Each cell: first exact proposal / top width. A dash is a miss in 144 proposals.')
    print('label         direct  engine-r   engine-g   response-r response-g held-r     held-g')
    for label, row in study['cases'].items():
        entries = [row['by_seed'][s][a] for s in ('engine','response','held') for a in ('random','guided')]
        def cell(r):
            return f"{r['first']}/{r['widths'][0]}" if r['widths'] else '-'
        print(f"{label:13} {row['direct']['terms']:2}     " + ' '.join(f'{cell(r):10}' for r in entries).rstrip())
    print('Original raw random and guided 144-proposal records matched, as did archived Intent scalar.')
    print('All 11 integer constructions: 4096 entries verified each, nonzero 14x14 minor.')
    for rule, counts in study['perturbations'].items():
        print(rule, json.dumps(counts, sort_keys=True))
    shop = data['printshop']
    print('Printshop: 60 legal records, 64 padded. 12 gcd groups, one write, nonzero 12x12 minor.')
    for k, o in shop['searches'].items():
        top = o['candidates'][0]
        print(k, 'first', o['first'], 'solutions', o['solutions'], 'top width', top['width'],
              'touches', top['touches'], 'same factors as winner', top['same_factors_as_winner'])
    print('Printshop: deterministic row gcd matches the archived winner up to permutation of terms.')
    a = shop['archived']
    print('Original measurements only. hist / intent CPU', round(a['paired_median'],4),
          'wins',a['wins'],'/',a['rounds'],'no new runtime timings.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true', help='write deterministic summary to evidence/memory')
    parser.add_argument('--read', action='store_true', help='display archived results without searching')
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Keep assertions enabled')
    if args.read and args.record:
        parser.error('choose at most one of --read and --record')
    os.nice(max(0, 15-os.nice(0)))
    target = ROOT/'evidence/memory/stability.json'
    if args.read:
        report(json.loads(target.read_text()))
    else:
        RAW = ROOT/'tools/raw42'
        INTENT = ROOT/'tools/intent42'
        sys.path[:0] = [str(RAW), str(INTENT)]
        import discover, reinvent, mystery, sealed_case
        from front import parse
        paths = [Path(__file__).resolve(), *(RAW/f for f in ('discover.py', 'reinvent.py', 'mystery.py')),
                 *(INTENT/f for f in ('front.py','sealed_case.py')),
                 *(ARCHIVE/f for f in ('mystery.json','intent-freeze.json','intent-blind.json'))]
        result = dict(inputs={str(f.relative_to(ROOT)):discover.dig(f) for f in paths},
                      invoice=invoice_study(), printshop=printshop())
        out = json.dumps(result, separators=(',', ':'))+'\n'
        if args.record:
            target.write_text(out)
        elif target.exists() and target.read_text() != out:
            raise ValueError('summary changed, review the evidence before updating')
        report(result)
