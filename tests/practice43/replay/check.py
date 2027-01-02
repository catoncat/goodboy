"""From the repo root, run python3 -B tests/practice43/replay/check.py."""
from collections import Counter, defaultdict
from functools import lru_cache
import os
from pathlib import Path
from random import Random
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
GB = Path(os.environ.get('GOODBOY', 'build/goodboy')).resolve()


def generate(r, k):
    n = r.randint(3, 8)
    worlds = r.randint(1, n - 1)
    actions = r.randint(2, 7)
    limit = r.randint(0 if k % 7 == 0 else 2, 9)
    goals = [int(r.random() < .12) for _ in range(n - 1)] + [1]
    types = [r.choice(['silent', 'silent', 'sensor', 'sensor', 'constant', 'mixed'])
             for _ in range(actions)]
    table = []
    for i in range(n):
        row = []
        for j, kind in enumerate(types):
            dest = r.randrange(n) if r.random() > .15 else n - 1
            cost = r.choice([0, 1, 1, 1, 1, 2, 2, 3])
            answer = 0
            if kind == 'sensor':
                answer = r.randint(1, 3)
                if k % 3 == 1:
                    dest = i
            elif kind == 'constant':
                answer = 1
                if k % 4 == 0:
                    dest = i
            elif kind == 'mixed':
                answer = r.randint(0, 2)
            if j == 0 and k % 6 == 0:
                dest, answer, cost = i, 1 + i % 3, 1
            row.append((dest, cost, answer))
        table.append(row)
    return worlds, actions, limit, goals, table


def reference(worlds, actions, limit, goals, table):
    # Each original history retains its own time, even after equal states
    # coincide. No lower bounds, shifted deadlines or action ranking.
    @lru_cache(None)
    def solve(states):
        if all(goals[i] for i, _ in states):
            return 0, ('',) * len(states)
        if any(t == 0 for _, t in states):
            return 65, ()
        best, trace = 65, ()
        for action in range(actions):
            parts = defaultdict(list)
            for k, (i, t) in enumerate(states):
                dest, cost, obs = table[i][action]
                if not cost or cost > t:
                    break
                parts[obs].append((k, dest, t - cost))
            else:
                if 0 in parts and len(parts) > 1:
                    continue
                runs = [''] * len(states)
                worst = 0
                for group in parts.values():
                    score, paths = solve(tuple((d, t) for _, d, t in group))
                    if score == 65:
                        break
                    worst = max(worst, score)
                    for (k, _, _), path in zip(group, paths):
                        runs[k] = path
                else:
                    value = worst + int(0 not in parts)
                    if value < best:
                        best = value
                        trace = tuple(f'{best}:{action},' + p for p in runs)
                        if best == 0:
                            break
        return best, trace

    best, trace = solve(tuple((i, limit) for i in range(worlds)))
    return str(best) + ''.join('/' + p for p in trace)


def run(*args, data='', status=0):
    p = subprocess.run(args, input=data, capture_output=True, text=True, timeout=30)
    if p.returncode != status:
        raise AssertionError((args, p.returncode, p.stderr[:500]))
    return p.stdout


def check_limits(probe, remember):
    # 64 * (63 + 1) concrete states fit. One more tick must report unknown.
    for args, expected in [('1 1 64 64', 64), ('1 1 63 64', 65),
                           ('64 64 63 63', 63), ('64 64 64 64', 66)]:
        rows = run(probe, *args.split()).splitlines()
        if [line.split()[:2] for line in rows] != [[str(i), str(expected)] for i in range(26)]:
            raise AssertionError((args, expected, rows))
    line = '93 ' + '64 ' * 5 + '10000001 ' * 24 + '0\n'
    learned = run(remember, data=line * 8192).strip()
    if len(learned) != 30 or not learned.startswith('939925'):
        raise AssertionError(learned)
    for bad in (line * 8193, '4294967389' + line[2:], line.replace('10000001', '4294967297'),
                line.replace('10000001', '10000002'), line.replace('64', '65')):
        if run(remember, data=bad, status=2):
            raise AssertionError('memory written for invalid lesson')
    print('64 questions, impossible, exhausted, 4096 states and lesson limits passed')


def main():
    r, tally = Random(20270102), Counter()
    with tempfile.TemporaryDirectory(prefix='goodboy-replay-') as tmp:
        d = Path(tmp)
        action = GB.with_name('action.boy')
        shape = run(GB.with_name('goodboy-cc'), '--experience-shape', action, HERE/'worlds.boy')
        # Keep the frontend-derived State equality and hash. Replace only main.
        (d/'shape.boy').write_text(shape)
        probe = d/'probe'
        run(GB, 'release', probe, action, GB.with_name('experience.boy'),
            d/'shape.boy', HERE/'worlds.boy', HERE/'trace.boy')
        run(GB, 'release', d/'remember', GB.with_name('remember.boy'))
        check_limits(probe, d/'remember')
        for k in range(980):
            case = generate(r, k)
            worlds, actions, limit, goals, table = case
            args = [str(worlds), str(actions), str(limit), ''.join(map(str, goals)),
                    ''.join(str(v) for row in table for cell in row for v in cell)]
            expected = reference(*case)
            actual = run(probe, *args).splitlines()
            if len(actual) != 26:
                raise AssertionError((k, len(actual)))
            for j, got in enumerate(actual):
                if got != expected:
                    raise AssertionError((k, j, args, expected, got))
            tally[expected.split('/')[0]] += 1
    print('980 tables x 26 searches, all reachable local values and actions matched', dict(sorted(tally.items())))


if __name__ == '__main__':
    main()
