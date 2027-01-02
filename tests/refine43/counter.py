"""Recount two frozen ledgers. Run python3 -B tests/refine43/counter.py at repo root.

No compiler, model, evaluator, learned card or held-out answers are consulted
outside the four recorded files. Removing a family changes the sum only.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass
import csv
from pathlib import Path

BASE = Path('evidence/refine43')
METHODS = (*range(20), *range(21, 26))
ARMS = ('paired', 'originals', '21')


def tsv(path):
    with (BASE/path).open(encoding='utf-8', newline='') as f:
        yield from csv.DictReader(f, delimiter='\t')


def lessons(name):
    groups = (BASE/'study'/name).read_text(encoding='ascii').split('end\n')
    assert groups.pop() == '', 'missing final end'
    return [block.splitlines() for block in groups]


def sign(x):
    return (x > 0) - (x < 0)


def wins(deltas):
    freq = Counter(sign(d) for d in deltas)
    return '/'.join(str(freq[k]) for k in (-1, 0, 1))


def study():
    positions = list(tsv('study/index.tsv'))
    fast, exact = lessons('pairs.txt'), lessons('exhaustive.txt')
    assert len(fast) == len(exact) == len(positions) == 553
    totals = [[0]*3, [0]*3]
    per_family, flows, edits, examples = Counter(), Counter(), Counter(), []
    feasible = changed = price_rows = 0
    for i, (index, a, b) in enumerate(zip(positions, fast, exact)):
        name, j = index['family'], int(index['index'])
        assert i == int(index['lesson']) and j == per_family[name]
        per_family[name] += 1
        # Only calls, refusals and limits on the box line may differ.
        s, t = a[0].split(), b[0].split()
        assert len(s) == len(t) == 9 and s[:6] == t[:6] and a[1:] == b[1:], (name, j)
        for total, header in zip(totals, (s, t)):
            counts = list(map(int, header[6:]))
            assert min(counts) >= 0 and sum(counts[1:]) <= counts[0]
            for k, v in enumerate(counts):
                total[k] += v
        tag, score, full, hi, keep, lo = s[:6]
        pair, edit, time, first, other = a[1].split()
        u, v = int(first), int(other)
        assert tag == 'box' and pair == 'pair' and u in METHODS and v in METHODS
        assert 0 <= int(score) <= 65 and 0 <= int(lo) <= int(time) <= int(hi) <= 64
        assert full == '1'*len(keep) and '1' in keep and len(edit) == len(keep)
        assert set(edit + keep) <= set('01') and all(x <= y for x, y in zip(keep, edit))
        views = list(dict.fromkeys([(full, hi), (edit, time), (keep, lo)]))
        assert len(a) == 2 + len(views)
        prices = []
        for row, (mask, budget) in zip(a[2:], views):
            tag, n, width, ticks, done, ratio, *cost = map(int, row.split())
            assert tag == 93 and width == mask.count('1') and ticks == int(budget)
            assert 0 <= done <= n <= 64 and n > 0 and ratio == ticks//(n+1)
            assert len(cost) == len(METHODS) and 0 <= min(cost) <= max(cost) < 10000001
            prices.append(dict(zip(METHODS, cost)))
        price_rows += len(prices)
        is_live = int(score) < 65
        feasible += is_live
        changed += is_live and len(views) > 1
        if u == v:
            continue
        assert (edit, time) != (full, hi)
        before, after = prices[:2]
        def winner(cost):
            return u if cost[u] < cost[v] else v if cost[u] > cost[v] else -1
        flows[is_live, u, v, winner(before), winner(after)] += 1
        if is_live:
            edits['mask' if time == hi else 'time' if edit == full else 'both'] += 1
        if (name, j) == ('confirm3', 11):
            examples.append((i, score, u, v, views, prices))
    print('STUDY   two teaching logs match outside the three counters')
    print('lessons', len(fast), 'source groups', len(per_family), 'price rows', price_rows,
          'individual prices compared', price_rows*len(METHODS))
    print('box probes / refused / unknown, excluding original solve, final checks and pricing')
    for label, counts in zip(('287', 'exact'), totals):
        print(label, *counts)
    print('probe calls saved', totals[1][0]-totals[0][0])
    print('feasible', feasible, 'changed corner', changed, 'changed method', sum(edits.values()),
          'edit type', dict(sorted(edits.items())))
    print('group   choice-before -> after    cheaper-before -> after   count  (-1 means a tie)')
    for (live, a, b, u, v), n in sorted(flows.items(), reverse=True):
        print('feasible' if live else 'impossible', f'{a}->{b}', f'{u}->{v}', n)
    live_flows = Counter()
    for (live, a, b, u, v), n in flows.items():
        if live:
            key = ('before choice twice' if a == u == v else
                   'after choice twice' if b == u == v else 'tie' if -1 in (u, v) else 'reversal')
            live_flows[key] += n
    print('feasible switches', dict(sorted(live_flows.items())), 'strict reversals', live_flows['reversal'])
    assert len(examples) == 1
    i, score, u, v, views, prices = examples[0]
    print('confirm3 index 11, zero-based lesson', i, 'answer', score, 'methods', u, v)
    for (mask, t), costs in zip(views, prices):
        print(' ', mask, 'time', t, 'costs', costs[u], costs[v], 'second minus first', costs[v]-costs[u])


@dataclass
class View:
    key: tuple
    score: int
    mask: str
    time: int
    picks: dict
    trials: dict

    def bill(self, arm, paid=True):
        k, p = self.picks[arm]
        estimate, checks, expanded, step, retry = self.trials[k]
        p = p if paid else 0
        # The archived retry rows already include the second cold search.
        return estimate + 2*p, checks + p, expanded, step + p, p, retry

    def extra(self, arm):
        return self.bill(arm)[0] - min(self.trials[k][0] for k in METHODS)


def read_exam():
    groups, metadata = defaultdict(dict), {}
    for r in tsv('sealed/trials.tsv'):
        family, i, label = r['family'], int(r['index']), r['view']
        key = family, i
        prefix = tuple(r[k] for k in list(r)[:list(r).index('method')])
        assert metadata.setdefault((key, label), prefix) == prefix
        x = [int(r[f'x{k}']) for k in range(21)]
        mask, t, score = r['mask'], int(r['time']), int(r['score'])
        assert set(mask) <= set('01') and mask.count('1') == x[1] and t == x[2]
        assert 0 < x[0] <= 64 and 0 < x[1] <= 64 and 0 <= score <= 65
        picks = {s: (int(r[s]), int(r['probe_'+s])) for s in ARMS[:2]}
        assert all(k in METHODS and p in (0, x[0]*x[1]) for k, p in picks.values())
        picks['21'] = (21, 0)
        view = groups[key].setdefault(label, View(key, score, mask, t, picks, {}))
        k = int(r['method'])
        trial = tuple(int(r[c]) for c in ('estimate', 'checks', 'expanded', 'step', 'retry'))
        assert k not in view.trials and min(trial) >= 0 and trial[4] in (0, 1)
        view.trials[k] = trial
    assert len(groups) == 64
    for key, members in sorted(groups.items()):
        assert set(members) == {'original', 'corner'}
        a, b = members['original'], members['corner']
        assert a.score == b.score and len(a.mask) == len(b.mask) and 0 <= b.time <= a.time
        assert a.mask == '1'*len(a.mask)
        for v in (a, b):
            assert set(v.trials) == set(range(26)) and v.trials[20][-1] == 0
        yield a, b


def compare(items, name):
    vectors = {s: [v.bill(s)[0] for v in items] for s in ARMS}
    totals = [sum(vectors[s]) for s in ARMS]
    free = [sum(v.bill(s, False)[0] for v in items) for s in ARMS[:2]]
    def delta(s):
        return [a-b for a, b in zip(vectors['paired'], vectors[s])]
    print(f'{name:15} {len(items):2}', *totals, *free,
          sum(delta('originals')), wins(delta('originals')), sum(delta('21')), wins(delta('21')))


def exam():
    all_cases = list(read_exam())
    families = sorted({a.key[0] for a, _ in all_cases})
    assert len(families) == 3
    sets = [('all', all_cases)]
    for omit in (False, True):
        for f in families:
            sets.append((('without-' if omit else '') + f,
                         [(a, b) for a, b in all_cases if (a.key[0] == f) != omit]))
    def eligible(a, b):
        return a.score < 65 and (a.mask, a.time) != (b.mask, b.time)
    print('\nSEALED   P=paired O=originals G=fixed method 21. Negative P-minus-X favors P.')
    print('Leave-one-family sums only, no retraining. W/T/L compares actual billed estimates.')
    print('All original inputs', len(all_cases), 'impossible', sum(a.score == 65 for a, _ in all_cases),
          'feasible changed pairs', sum(eligible(a, b) for a, b in all_cases))
    for corner in (False, True):
        print('\n' + ('Edited endpoints, feasible changed pairs only' if corner else 'Original presentations, all inputs'))
        print('group            n P O G P-free O-free P-O W/T/L P-G W/T/L')
        for name, group in sets:
            items = [b for a, b in group if eligible(a, b)] if corner else [a for a, b in group]
            compare(items, name)
            if name == 'all':
                pooled = items
        print('pooled: method estimate checks expanded step probes retries')
        for arm in ARMS:
            print(arm, *map(sum, zip(*(v.bill(arm) for v in pooled))))
        for arm in ARMS[1:]:
            deltas = [v.bill('paired', False)[0]-v.bill(arm, False)[0] for v in pooled]
            print('without probe charges P minus', arm, sum(deltas), 'W/T/L', wins(deltas))
        print('P selections', dict(sorted(Counter(v.picks['paired'][0] for v in pooled).items())))
    print('\nEndpoint regret: each endpoint minus its own best of 25, take worse per pair.')
    print('group            n   P/O/G sum of maxima   P/O/G changed choices   P-O W/T/L   P-G W/T/L')
    for name, group in sets:
        pairs = [(a, b) for a, b in group if eligible(a, b)]
        worst = {s: [max(a.extra(s), b.extra(s)) for a, b in pairs] for s in ARMS}
        changes = [sum(a.picks[s][0] != b.picks[s][0] for a, b in pairs) for s in ARMS]
        print(f'{name:15} {len(pairs):2}', *(sum(worst[s]) for s in ARMS), *changes,
              *(wins(p-q for p, q in zip(worst['paired'], worst[s])) for s in ARMS[1:]))
        if name == 'all':
            for arm in ARMS:
                value, key = max((w, a.key) for w, (a, b) in zip(worst[arm], pairs))
                print('largest single-pair extra', arm, value, *key)
    print('Probes cost one check and one rule call. Free columns remove both hypothetically.')
    print('The ledger counts work, not time. Variants within one family are related.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('run without -O')
    study()
    exam()
