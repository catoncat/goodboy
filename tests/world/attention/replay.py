"""Replay Delta from a common opening. Only the prefix is used for selection."""
from collections import Counter, defaultdict
import hashlib
import subprocess

from delta import replay

PEOPLE = range(40)
EXTRA = 'normal delayed class control_cost delay_cost through_today deferred_path normal_next'.split()
SUMMARY = ('condition method n hit both reverse neither low_hits low_choices repayment_choices '
           'reference_wins ties reference_losses extensions').split()


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def town(args, actors=()):
    raw = subprocess.check_output(['./town', *map(str, [*args, *actors])], text=True)
    lines = iter(raw.splitlines())
    prefix = {}
    days = prefix
    branches = []
    for line in lines:
        tag, *tail = line.split()
        if tag == 'B':
            days = {}
            branches.append((int(tail[0]), days))
            continue
        d, n, cost = map(int, tail)
        assert tag == 'T' and d not in days
        acts = {}
        for _ in range(n):
            key, i, action, j = next(lines).split()
            i, j = int(i), int(j)
            assert key == 'A' and i in PEOPLE and j in PEOPLE and i not in acts
            acts[i] = action, j
        assert list(acts) == sorted(acts)
        days[d] = acts, cost
    cut = args[-1]
    assert list(prefix) == list(range(1, cut if actors else cut + 1))
    assert [i for i, _ in branches] == ([40, *actors] if actors else [])
    assert all(list(ds) == [cut, cut + 1] for _, ds in branches)
    return raw, prefix, branches


def stock_check(args, days):
    stock = replay('./stock', *args[:5])
    for d, (acts, cost) in days.items():
        assert acts == {i: (x, j) for i, x, j, _, _ in stock[d]['actions']}, (args, d)
        assert cost == stock[d]['trials'], (args, d)


def event(day, i):
    return day[0].get(i, ('-', i))[0]


def observe(args, check=False):
    raw, days, _ = town(args)
    if check:
        stock_check(args, days)
    return [[event(day, i) for day in days.values()] for i in PEOPLE], digest(raw)


def fingerprint(days):
    lines = []
    for d, (acts, cost) in days.items():
        lines.append(f'T {d} {len(acts)} {cost}\n')
        lines.extend(f'A {i} {x} {j}\n' for i, (x, j) in acts.items())
    return digest(''.join(lines))


def trace(days, i):
    # The resident can still receive approaches during a delayed turn.
    out = []
    for d, (acts, _) in days.items():
        own = '.'.join(map(str, acts[i])) if i in acts else '-'
        others = [f'in.{x}.{p}' for p, (x, j) in acts.items() if j == i and p != i]
        out.append(f'{d}=' + ','.join([own, *others]))
    return ' '.join(out)


def reveal(cases, picks, methods, check):
    groups = defaultdict(dict)
    for r in picks:
        group = groups[r['condition'], int(r['seed'])]
        assert r['method'] not in group
        group[r['method']] = r
    results = []
    for ix, c in enumerate(cases):
        args = c['args']
        t = args[-1]
        group = groups.pop((c['condition'], args[0]))
        assert tuple(group) == methods
        ids = [int(r['actor']) for r in group.values()]
        _, early, branches = town(args, ids)
        base = branches[0][1]
        prefix = {**early, t: base[t]}
        assert fingerprint(prefix) == c['prefix'], args
        if check(ix):
            stock_check(args, {**early, **base})
        copies = {}
        for r, (i, arm) in zip(group.values(), branches[1:]):
            assert copies.setdefault(i, arm) == arm, (args, i)
            assert i not in arm[t][0]
            assert int(r['day']) == t and event(base[t], i) == r['cue']
            y = r['target']
            assert y != '-' and y not in [event(prefix[d], i) for d in (t-2, t-1, t)]
            normal, delayed = event(base[t+1], i), event(arm[t+1], i)
            kind = ['neither', 'reverse', 'hit', 'both'][2 * (normal == y) + (delayed == y)]
            result = dict(r, normal=normal, delayed=delayed,
                          control_cost=sum(day[1] for day in base.values()),
                          delay_cost=sum(day[1] for day in arm.values()),
                          through_today=trace({d: prefix[d] for d in range(t-7, t+1)}, i),
                          deferred_path=trace(arm, i), normal_next=trace({t+1: base[t+1]}, i))
            result['class'] = kind
            results.append(result)
    assert not groups and len(results) == len(picks)
    return results


def summaries(rows, ref):
    """Reconstruct the four outcomes and compare within condition and seed."""
    def key(r):
        return r['condition'], r['seed']

    def hit(r):
        return r['class'] == 'hit'

    for r in rows:
        flag = (r['normal'] == r['target'], r['delayed'] == r['target'])
        assert r['class'] == {(True, False): 'hit', (False, True): 'reverse',
                              (True, True): 'both', (False, False): 'neither'}[flag]
    for cond in [*dict.fromkeys(r['condition'] for r in rows), 'all']:
        subset = [r for r in rows if cond == 'all' or r['condition'] == cond]
        base = {key(r): r for r in subset if r['method'] == ref}
        for method in dict.fromkeys(r['method'] for r in rows):
            group = [r for r in subset if r['method'] == method]
            assert len(group) == len(base) and {key(r) for r in group} == base.keys()
            for r in group:
                assert all(r[k] == base[key(r)][k] for k in ('actors', 'questions', 'control_cost'))
            counts = Counter(r['class'] for r in group)
            low = [r for r in group if int(r['prior_ppm']) < 100_000]
            pairs = Counter(hit(base[key(r)]) - hit(r) for r in group)
            cost = sum(r['control_cost'] + r['delay_cost'] for r in group)
            yield [cond, method, len(group), *(counts[k] for k in ('hit', 'both', 'reverse', 'neither')),
                   sum(map(hit, low)), len(low), sum(r['target'] == 'Repay' for r in group),
                   pairs[1], pairs[0], pairs[-1], cost]


def life_records():
    """Post-score stock ledger. No balance or partner is sent to notice."""
    yield 'seed actor day action partner coins meals grain loaves skill shifts debts claims'.split()
    for seed, i, last in [(9201, 7, 19), (9202, 37, 20), (9211, 4, 29), (9215, 26, 33)]:
        for d, day in enumerate(replay('./stock', seed)[:last+1]):
            actions = {p: (a, j) for p, a, j, _, _ in day['actions']}
            yield [seed, i, d, *actions.get(i, ('-', '-')), *day['people'][i]]
