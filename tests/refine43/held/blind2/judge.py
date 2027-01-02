"""Independent time oracle and black-box driver. Run judge.py TOOL [MEMORY]."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
from pathlib import Path
import select
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
KINDS = ('00', '01', '10', '11')
START = frozenset(product(KINDS, range(4)))
NAMES = ('left', 'right', 'pair', 'advance', 'fix-0', 'fix-1', 'fix-2', 'fix-3',
         'bath-0', 'bath-1', 'archive')
PRICES = (1, 1, 2, 1, 1, 1, 1, 1, 3, 3, 8)
# The four press plates, in batch order. Uppercase letters are complemented
# recipe digits. Each two-character string describes one physical column.
PLATES = (('00', 'a0', 'ab', 'ab'),
          ('00', 'a1', 'Ab', 'ab'),
          ('11', 'A0', 'aB', 'ab'),
          ('11', 'A1', 'AB', 'ab'))


def reading(form, column, port, truth):
    kind, batch = truth
    raw = PLATES[batch][column]
    if form != 'straight' and batch in (2, 3) and column in (1, 2):
        raw = raw[::-1]
    if form == 'worn' and batch in (1, 3) and column == 3:
        raw = 'aB'
    a, b = kind
    chars = raw.translate(str.maketrans('abAB', a + b + str(1-int(a)) + str(1-int(b))))
    return chars if port == 2 else chars[port]


@lru_cache(None)
def groups(form, column, port, states):
    parts = defaultdict(set)
    for truth in states:
        parts[reading(form, column, port, truth)].add(truth)
    return {key: frozenset(values) for key, values in parts.items()}


def services(states):
    kinds = {kind for kind, _ in states}
    if len(kinds) == 1:
        yield 4 + KINDS.index(next(iter(kinds)))
    if len({k[0] for k in kinds}) == 1:
        yield 8 + int(next(iter(kinds))[0])
    yield 10


@lru_cache(None)
def duration(form, column, states, cap):
    # Invert the objective. What is the least time needed, given a read
    # allowance? Every nonterminal operation advances precisely one column.
    best = min(PRICES[k] for k in services(states))
    if column < 4:
        best = min(best, 1 + duration(form, column+1, states, cap))
        if cap:
            for port in range(3):
                branches = groups(form, column, port, states).values()
                elapsed = PRICES[port] + max(duration(form, column+1, g, cap-1) for g in branches)
                best = min(best, elapsed)
    return best


def optimum(form, column, states, ticks):
    return next((q for q in range(5-column)
                 if duration(form, column, states, q) <= ticks), None)


def choose(form, column, states, ticks, panel):
    q = optimum(form, column, states, ticks)
    if q is None:
        raise AssertionError('infeasible continuation')
    order = (0, 1) if panel == 'LR' else (1, 0)
    for port in (*order, *range(2, 11)):
        left = ticks - PRICES[port]
        if port >= 4:
            if port in services(states) and left >= 0:
                return port
        elif column < 4:
            if port == 3:
                if duration(form, column+1, states, q) <= left:
                    return port
            elif q and all(duration(form, column+1, g, q-1) <= left
                           for g in groups(form, column, port, states).values()):
                return port
    raise AssertionError('no optimal next move')


def play(cmd, row, truth, prefixes):
    form, t, panel = row
    column, ticks, states, asks = 0, int(t), START, 0
    history = []
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, bufsize=0) as p:
        try:
            while True:
                a = choose(form, column, states, ticks, panel)
                want = ('ask ' if a < 3 else 'do ') + NAMES[a]
                if not select.select([p.stdout], [], [], 5)[0]:
                    raise AssertionError((row, history, 'timeout'))
                line = p.stdout.readline().decode().rstrip('\n')
                if line != want or prefixes.setdefault(tuple(history), line) != line:
                    raise AssertionError((row, truth, history, want, line))
                history.append(line)
                ticks -= PRICES[a]
                if ticks < 0:
                    raise AssertionError((row, 'late'))
                if a >= 4:
                    if a not in services({truth}):
                        raise AssertionError((row, truth, 'wrong treatment'))
                    tail, err = p.communicate(timeout=5)
                    if p.returncode != 0 or tail != b'done\n' or err:
                        raise AssertionError((row, tail, err))
                    return asks
                if a < 3:
                    answer = reading(form, column, a, truth)
                    states = groups(form, column, a, states)[answer]
                    history.append(answer)
                    asks += 1
                    p.stdin.write((answer+'\n').encode())
                column += 1
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()


def verify(cmd, row, best):
    known = {}
    worst = max(play(cmd, row, truth, known) for truth in sorted(START))
    if worst != best:
        raise AssertionError((row, best, worst))
    errors = 0
    for prefix, line in known.items():
        if not line.startswith('ask '):
            continue
        # Each prefix alternates public commands and supplied instrument digits.
        answers = ''.join(x+'\n' for x in prefix if x.isdigit())
        expected = [x for x in prefix if not x.isdigit()] + [line]
        for bad in ('', 'not-a-reading\n'):
            r = subprocess.run(cmd, input=answers+bad, text=True, capture_output=True, timeout=10)
            if r.returncode != 2 or r.stdout.splitlines() != expected:
                raise AssertionError((row, prefix, bad, r.returncode, r.stdout))
            errors += 1
    return errors


def main():
    if len(sys.argv) not in (2, 3):
        raise SystemExit('usage: judge.py TOOL [MEMORY]')
    tool = Path(sys.argv[1]).resolve()
    options = ['--memory', Path(sys.argv[2]).resolve()] if len(sys.argv) == 3 else []
    rows = [tuple(row.split('\t')) for row in (HERE/'cases.tsv').read_text().splitlines()]
    expected = [(form, str(t), panel) for form in ('straight', 'weave', 'worn')
                for t in range(3, 9) for panel in (('LR', 'RL') if t == 4 else ('LR',))]
    if rows != expected:
        raise AssertionError('changed fixture')
    counts = Counter()
    live_runs = live_errors = plan_runs = plan_errors = 0
    with tempfile.TemporaryDirectory(prefix='tag-oracle-') as tmp:
        app = Path(tmp)/'live'
        subprocess.run([tool, 'controller', *options, app, HERE/'model.boy'], check=True, timeout=45)
        for k, row in enumerate(rows):
            cmd = [app, *row]
            best = optimum(row[0], 0, START, int(row[1]))
            counts[str(best)] += 1
            source, binary = Path(tmp)/f'{k}.boy', Path(tmp)/f'p{k}'
            if options:
                r = subprocess.run([tool, 'plan', *options, source, HERE/'model.boy', '--', *row],
                                   capture_output=True, timeout=45)
                if r.returncode != (3 if best is None else 0) or source.exists() != (best is not None):
                    raise AssertionError((row, 'plan', r.returncode, r.stderr))
            if best is None:
                p = subprocess.run(cmd, input=b'', capture_output=True, timeout=10)
                if p.returncode != 3 or p.stdout:
                    raise AssertionError((row, p.returncode, p.stdout, p.stderr))
                continue
            live_errors += verify(cmd, row, best)
            live_runs += len(START)
            if options:
                if f'Worst observations {best},' not in source.read_text():
                    raise AssertionError((row, 'wrong plan header'))
                subprocess.run([tool, 'release', binary, source], check=True, timeout=45)
                plan_errors += verify([binary], row, best)
                plan_runs += len(START)
                source.unlink()
                binary.unlink()
    print('rows', len(rows), 'minimum worst reads', dict(sorted(counts.items())))
    print('controller complete histories', live_runs, 'invalid replies or EOF rejected', live_errors)
    if options:
        print('plan complete histories', plan_runs, 'invalid replies or EOF rejected', plan_errors)
    print('No-guarantee exit 3, local optima, action ties, deadlines and final treatments passed.')


if __name__ == '__main__':
    main()
