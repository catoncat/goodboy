"""Paired native runs. delta.replay audits every transaction independently."""
import argparse
from collections import Counter
import csv
import io
from pathlib import Path
import subprocess
import sys
import tempfile

from family import make

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from delta import replay, ROOT, HOST

REGULAR = [(314159 + 104729 * k, int(k % 4 < 2), 5 * (k % 8) if k % 2 else 40, 1 + k % 4)
           for k in range(24)]
DEV = [(1, 1, 40, 2), (2, 1, 10, 4), (3, 0, 25, 1), (4, 1, 30, 3),
       (5, 1, 10, 1), (9999, 0, 40, 2)]
SECTIONS = ['dev', 'grid', 'new']
COSTS = {'Buy': '1u+coin[target]', 'Crew': '1u+coin[target]/4u'}
PLANS = {'base': {}, 'buy': {'Buy': COSTS['Buy']}, 'crew': {'Crew': COSTS['Crew']}, 'both': COSTS}
KEYS = ('backlog', 'meals', 'current', 'short', 'debts', 'skills', 'work', 'clipped',
        'gain', 'same', 'loss', 'max_gain', 'max_loss')


def policy(costs, limit):
    text = (ROOT / 'examples/delta_union.boy').read_text()
    for step, cost in costs.items():
        line, = [s for s in text.splitlines() if s.lstrip().split()[0].rstrip(':') == step]
        text = text.replace(line, line.replace(':', ' cost ' + cost + ':', 1))
    if costs == COSTS:
        assert text == (ROOT / 'examples/delta_flow.boy').read_text()
    return text.replace('limit 180u', f'limit {limit}u')


def build(gb, work, name, costs, limit, host=HOST):
    rules = Path(work, name + '.boy')
    exe = rules.with_suffix('')
    rules.write_text(policy(costs, limit))
    subprocess.run([gb, 'release', exe, rules, host], check=True)
    return exe


def measure(days, before):
    final = days[-1]['people']
    debts = [max(0, (day + 3) // 4 - person[1]) for day, state in enumerate(days[1:], 1)
             for person in state['people']]
    delta = [p[1] - b[1] for p, b in zip(final, before[-1]['people'], strict=True)]
    return dict(zip(KEYS, (sum(debts), sum(p[1] for p in final), debts.count(0),
                           sum(p[1] <= 12 for p in final), sum(p[6] for p in final),
                           sum(p[4] for p in final), sum(d['trials'] for d in days),
                           sum(d['clipped'] for d in days), sum(v > 0 for v in delta),
                           delta.count(0), sum(v < 0 for v in delta),
                           max(0, *delta), max(0, *(-v for v in delta))), strict=True))


def openings(section):
    if section == 'new':
        return [((), make(i)) for i in range(1, 25)]
    return [(a, None) for a in (DEV if section == 'dev' else REGULAR)]


def run(gb, sections, plans, limits, smoke, rotation):
    with tempfile.TemporaryDirectory() as work:
        host = HOST
        if rotation:
            host = Path(work, 'rotating.boy')
            marker = '        var n = 0u;'
            code = HOST.read_text()
            assert code.count(marker) == 1
            step = '        if d > 0u { rotate_turns(a, ' + str(rotation) + 'u); }'
            host.write_text(code.replace(marker, step + '\n' + marker))
        target = io.StringIO() if smoke else sys.stdout
        out = csv.DictWriter(target, delimiter='\t', lineterminator='\n',
                             fieldnames=['set', 'limit', 'case', 'plan', *KEYS])
        out.writeheader()
        for limit in limits:
            progs = {n: build(gb, work, n, c, limit, host) for n, c in plans.items()}
            for section in sections:
                rows = openings(section)
                if smoke:
                    rows = [rows[-1]]
                for number, (args, panel) in enumerate(rows, 1):
                    for name, prog in progs.items():
                        ds = replay(prog, *args, panel=panel, limit=limit, union=1, rotation=rotation)
                        if name == 'base':
                            before = ds
                        row = measure(ds, before)
                        if smoke:
                            assert all(0 <= p[1] <= 24 for p in ds[-1]['people'])
                        out.writerow({'set': section, 'case': len(openings(section)) if smoke else number,
                                      'limit': limit, 'plan': name, **row})
                    sys.stdout.flush()
        if smoke:
            target.seek(0)
            with (HERE / 'paired.tsv').open() as f:
                expected = {(r['set'], r['limit'], r['case'], r['plan']): r for r in
                            csv.DictReader(f, delimiter='\t')}
            for r in csv.DictReader(target, delimiter='\t'):
                assert r == expected[r['set'], r['limit'], r['case'], r['plan']], r
            print('Paired market checks passed')


def summary(stream):
    groups, best = {}, {}
    for row in csv.DictReader(stream, delimiter='\t'):
        loc = row['set'], row['limit'], row['case']
        plan = row['plan']
        key = loc[:2] + (plan,)
        agg = groups.setdefault(key, Counter())
        for field in KEYS:
            value = int(row[field])
            if field.startswith('max_'):
                agg[field] = max(agg[field], value)
            else:
                agg[field] += value
        if plan == 'base':
            best[loc] = int(row['backlog'])
        diff = int(row['backlog']) - best[loc]
        agg['less' if diff < 0 else 'more' if diff > 0 else 'even'] += 1
    keys = [*KEYS, 'less', 'even', 'more']
    print('set', 'limit', 'plan', *keys, sep='\t')
    for key, agg in groups.items():
        print(*key, *(agg[k] for k in keys), sep='\t')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('gb', nargs='?', default='build/goodboy')
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--summary', action='store_true')
    mode.add_argument('--smoke', action='store_true')
    mode.add_argument('--probes', action='store_true')
    ap.add_argument('--sections', nargs='+', choices=SECTIONS, default=SECTIONS)
    ap.add_argument('--limits', nargs='+', type=int, default=[180, 4096])
    ap.add_argument('--rotate', type=int, default=0, help='shift the first actor after each day')
    opts = ap.parse_args()
    if opts.rotate and (opts.smoke or opts.summary or opts.probes or not 0 < opts.rotate < 40):
        ap.error('use a rotation of 1..39 with a paired run')
    if opts.summary:
        summary(sys.stdin)
    elif opts.probes:
        from variants import ROUNDS
        probes = {'base': {}}
        for n, costs in enumerate(ROUNDS, 1):
            probes.update({f'r{n}-{k}': v for k, v in costs.items()})
        run(opts.gb, ['dev'], probes, [180], False, 0)
    else:
        run(opts.gb, opts.sections, PLANS, [180] if opts.smoke else opts.limits, opts.smoke, opts.rotate)
