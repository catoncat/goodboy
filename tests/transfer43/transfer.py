"""The adapter and the grid judge run separately from the frozen Goodboy learner."""
import argparse
import csv
import hashlib
import random
import statistics
import subprocess
from pathlib import Path
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'google'
BUDGETS = (50_000, 2_000_000)
LESSONS = (0, 10, 50, 100)


def boards():
    for part in (1, 2):
        lines = iter((SOURCE / f'{part}.in').read_text().splitlines())
        for case in range(1, int(next(lines)) + 1):
            h, w = map(int, next(lines).split())
            grid = [next(lines) for _ in range(h)]
            assert all(len(s) == w for s in grid)
            caves = sorted(x for x in ''.join(grid) if x.isdigit())
            assert caves == list('0123456789'[:len(caves)])
            n = sum(v != '#' for s in grid for v in s)
            for cave in caves:
                yield f'{part}.{case}.{cave}', grid, cave, n
        assert not any(lines)


def convert(grid, cave):
    flat = ''.join(grid)
    indexes = {p: i for i, p in enumerate(p for p, v in enumerate(flat) if v != '#')}
    n = len(indexes)
    moves = [[indexes.get(p + offset, i) for p, i in indexes.items()]
             for offset in (-1, 1, len(grid[0]))]
    # Least fixed point of individual reachability. No collective plan enters here.
    target = indexes[flat.index(cave)]
    can = {target}
    while True:
        before = len(can)
        for row in moves:
            can.update(i for i, v in enumerate(row) if v in can)
        if len(can) == before:
            break
    goal = [target if i in can else n for i in range(n)]
    return moves + [goal]


def encode(tables, rng=None):
    n = len(tables[-1])
    if rng is not None:
        p = rng.sample(range(n), n) + [n]
        renamed = []
        for row in tables:
            mapped = [0] * n
            for i, v in enumerate(row):
                mapped[p[i]] = p[v]
            renamed.append(mapped)
        tables = renamed
    return ' '.join(map(str, [n, len(tables)-1] + sum(tables, [])))


def invoke(binary, code, limit, data):
    t = perf_counter_ns()
    raw = subprocess.check_output([binary, str(code), str(limit)], input=data, timeout=60)
    elapsed = perf_counter_ns() - t
    return raw.decode().splitlines(), elapsed


def solve(binary, kit, out):
    course = (kit / 'tests/experience43/course.txt').read_bytes()
    assert hashlib.sha256(course).hexdigest() == '3bd1a7ee849527706407a1bad61c2572a3aef89a7e2fbbbfd7e64f898e79247a'
    lesson, learn_ns = invoke(binary, 'train', BUDGETS[1], course)
    assert len(lesson) == 100
    memory = {k: int(lesson[k-1].split()[0]) if k else 0 for k in LESSONS}
    (out / 'training.txt').write_text('\n'.join(lesson) + '\n')
    tasks = {key: convert(grid, cave) for key, grid, cave, n in boards() if 2 <= n <= 64}
    rng = random.Random(17071833)
    with (out / 'predictions.csv').open('w') as f, (out / 'times.csv').open('w') as g:
        wr = csv.writer(f, lineterminator='\n')
        timer = csv.writer(g, lineterminator='\n')
        wr.writerow('rename case budget learned code word reads trials rounds'.split())
        timer.writerow('rename budget learned rep ns'.split())
        timer.writerow([0, BUDGETS[1], 'train', 0, learn_ns])
        for copy in range(17):
            inputs = [encode(t, rng if copy else None) for t in tasks.values()]
            data = ('\n'.join(inputs)+'\n').encode()
            if copy == 0:
                assert not set(course.splitlines()).intersection(data.splitlines())
                print('translated', len(inputs), 'unique', len(set(inputs)), hashlib.sha256(data).hexdigest())
            for limit in (BUDGETS if not copy else BUDGETS[:1]):
                saved = {}
                keys = list(LESSONS if not copy else (0, 100))
                for rep in range(1 if copy else 7):
                    order = keys[rep % len(keys):] + keys[:rep % len(keys)]
                    for k in order:
                        records, ns = invoke(binary, memory[k], limit, data)
                        timer.writerow([copy, limit, k, rep, ns])
                        assert len(records) == len(tasks)
                        if rep:
                            assert records == saved[k]
                            continue
                        saved[k] = records
                        for case, row in zip(tasks, records):
                            word, cost, trials, rounds = row.split()
                            assert 0 <= int(cost) <= limit
                            wr.writerow([copy, case, limit, k, memory[k], word, cost, trials, rounds])
                if not copy:
                    assert saved[50] == saved[100]
    print('course', memory, 'done, no official answer files read')


def official():
    expected = {}
    for part in (1, 2):
        case = 0
        for line in (SOURCE / f'{part}.ans').read_text().splitlines():
            if line.startswith('Case'):
                case += 1
                assert line == f'Case #{case}:'
            elif line.strip():
                c, count, status = line.split()
                assert status in ('Lucky', 'Unlucky') and c.endswith(':')
                key = f'{part}.{case}.{c[:-1]}'
                assert key not in expected
                expected[key] = (int(count), status == 'Lucky')
    return expected


def metrics(rows, base):
    assert rows.keys() == base.keys()
    common = [k for k in rows if rows[k][0] != '?' and base[k][0] != '?']
    gain = [k for k in rows if rows[k][0] != '?' and base[k][0] == '?']
    loss = [k for k in rows if rows[k][0] == '?' and base[k][0] != '?']
    return [len(rows), len(common)+len(gain), len(gain), len(loss),
            sum(v[0] == '-' for v in rows.values()), sum(v[0] == '_' for v in rows.values()),
            sum(v[1] for v in rows.values()), sum(base[k][1] for k in common),
            sum(rows[k][1] for k in common), sum(rows[k][1] < base[k][1] for k in common),
            sum(rows[k][1] > base[k][1] for k in common)]


def verify(out):
    from cavecheck import check
    expected = official()
    cases = {key: (g, c, n) for key, g, c, n in boards()}
    assert cases.keys() == expected.keys()
    ready = {key: x for key, x in cases.items() if 2 <= x[2] <= 64}
    with (out / 'coverage.csv').open('w') as f:
        wr = csv.writer(f, lineterminator='\n')
        wr.writerow(['case', 'tiles', 'starts', 'lucky', 'eligible'])
        for key, (grid, cave, n) in cases.items():
            count, lucky = expected[key]
            if key in ready:
                assert sum(v != n for v in convert(grid, cave)[-1]) == count
            check(grid, cave, count, lucky, '?')
            wr.writerow([key, n, count, int(lucky), int(key in ready)])
    for part in '12':
        keys = [k for k in cases if k.startswith(part+'.')]
        print('subtask', part, 'caves', len(keys), 'eligible', sum(k in ready for k in keys))
    times = {}
    with (out / 'times.csv').open() as f:
        for r in csv.DictReader(f):
            if r['learned']=='train':
                continue
            key = tuple(int(r[x]) for x in ('rename','budget','learned'))
            times.setdefault(key, []).append(int(r['ns']))
    groups = {}
    with (out / 'predictions.csv').open() as f:
        for r in csv.DictReader(f):
            idx = tuple(int(r[x]) for x in ('rename','budget','learned'))
            grid, cave, _ = ready[r['case']]
            group = groups.setdefault(idx,{})
            assert r['case'] not in group and 0 <= int(r['reads']) <= idx[1]
            check(grid, cave, *expected[r['case']], r['word'])
            group[r['case']] = (r['word'], int(r['reads']), int(r['trials']))
    assert set(groups) == {(0,b,k) for b in BUDGETS for k in LESSONS} | {
        (i, BUDGETS[0], k) for i in range(1,17) for k in (0,100)}
    assert all(g.keys() == ready.keys() for g in groups.values())
    with (out/'summary.csv').open('w') as f:
        wr = csv.writer(f, lineterminator='\n')
        wr.writerow('rename budget learned total correct gains losses negative empty reads common_base common_reads fewer more ns'.split())
        for (copy, budget, k), group in sorted(groups.items()):
            base = groups[copy,budget,0]
            values = metrics(group, base)
            runs = times[copy,budget,k]
            assert len(runs) == (1 if copy else 7)
            wr.writerow([copy, budget, k, *values, int(statistics.median(runs))])
            if not copy:
                first = next(iter(ready))
                print(budget,k,values, 'first',first,group[first])
                if k == 100:
                    for desc in ('gain','loss'):
                        print(desc, [j for j in group if (group[j][0]=='?')==(desc=='loss')
                                     and (base[j][0]=='?')==(desc=='gain')])
                    nontrivial = [j for j in group if expected[j][0] > 1]
                    print('multiple starts',metrics({j:group[j] for j in nontrivial},
                                                    {j:base[j] for j in nontrivial}))
    with (out/'maps.csv').open('w') as f:
        wr = csv.writer(f, lineterminator='\n')
        wr.writerow('map budget total correct gains losses negative empty reads common_base common_reads fewer more'.split())
        for b in BUDGETS:
            for key in dict.fromkeys(j.rsplit('.',1)[0] for j in ready):
                pair = [{j:r for j,r in groups[0,b,k].items() if j.startswith(key+'.')} for k in (100,0)]
                wr.writerow([key,b,*metrics(*pair)])
    print('All predictions checked', sum(map(len,groups.values())))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Python assertions required')
    parser = argparse.ArgumentParser()
    parser.add_argument('stage',choices=('solve','verify'))
    parser.add_argument('out',type=Path)
    parser.add_argument('--binary',type=Path)
    parser.add_argument('--kit',type=Path)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    if args.stage == 'solve':
        if not args.binary or not args.kit:
            parser.error('provide --binary and --kit when solving')
        solve(args.binary.resolve(), args.kit, args.out)
    else:
        verify(args.out)
