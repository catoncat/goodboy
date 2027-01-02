"""Independent time-by-read-budget oracle for an opaque four-bin separator."""
from functools import lru_cache
from itertools import permutations
from pathlib import Path
import argparse
import os
import select
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TARGET = (1, 2, 3, 4)
WORLD = tuple(permutations(TARGET))
NAMES = ('check-1', 'check-2', 'check-3', 'panel',
         'drop-1', 'drop-2', 'drop-3', 'auto-1', 'auto-2', 'auto-3')
COST = (1, 1, 1, 2, 1, 1, 1, 3, 3, 3)


def starts(manifest):
    return frozenset(p for p in WORLD if manifest == 'all' or
                     (manifest == 'edge' and p[0] > p[1]) or
                     (manifest == 'pallet' and p[0] == 4))


def signs(p):
    return ''.join('D' if a > b else 'U' for a, b in zip(p, p[1:]))


def advance(p, a):
    if a < 4:
        reply = signs(p)
        return (reply if a == 3 else reply[a]), p
    i = (a - 4) % 3
    if a < 7 and p[i] < p[i+1]:
        return None
    return '', p[:i] + tuple(sorted(p[i:i+2])) + p[i+2:]


@lru_cache(None)
def groups(states, a):
    after = {}
    for p in states:
        step = advance(p, a)
        if step is None:
            return {}
        key, nxt = step
        after.setdefault(key, set()).add(nxt)
    return {key: frozenset(group) for key, group in after.items()}


@lru_cache(None)
def shortest(states, cap):
    if states == {TARGET}:
        return 0
    times = []
    for a, price in enumerate(COST):
        if cap == 0 and a < 4:
            continue
        children = groups(states, a)
        if not children or states in children.values():
            continue
        times.append(price + max(shortest(group, cap - (a < 4)) for group in children.values()))
    return min(times)


def minimum(states, ticks):
    return next((q for q in range(ticks+1) if shortest(states, q) <= ticks), None)


def cases():
    for manifest in ('all', 'edge', 'pallet'):
        s = starts(manifest)
        times = sorted({shortest(s, q) for q in range(19)})
        for t in [times[0]-1] + times:
            yield manifest, str(t), '0123456789'
            if t in (times[0]-1, times[0], times[-1]):
                yield manifest, str(t), '9876543210'


def transcript(states, ticks, buttons, p):
    answers, expected = [], []
    while states != {TARGET}:
        q = minimum(states, ticks)
        if q is None:
            raise AssertionError('no continuation')
        # Use the allowance only to decide this node. Before taking the next
        # action, optimize again for the actual answer branch. A silent no-op
        # may win the documented tie even though it cannot improve time.
        for a in buttons:
            children = groups(states, a)
            cap = q - (a < 4)
            if children and cap >= 0 and all(
                COST[a] + shortest(group, cap) <= ticks for group in children.values()
            ):
                break
        else:
            raise AssertionError('oracle found no legal continuation')
        answer, p = advance(p, a)
        if answer:
            answers.append(answer)
        expected.append(('ask ' if answer else 'do ') + NAMES[a])
        states = children[answer]
        ticks -= COST[a]
        if ticks < 0 or p not in states:
            raise AssertionError('invalid history')
    return answers, expected + ['done']


def run(*cmd, data='', status=0):
    p = subprocess.run(cmd, input=data, capture_output=True, text=True, timeout=30)
    if p.returncode != status:
        raise AssertionError((cmd, p.returncode, p.stderr[:200]))
    return p.stdout


def execute(cmd, answers, target):
    # The real starting arrangement is never an argument. Send exactly one
    # instrument reply after each verified request, never before.
    pending = list(answers)
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, bufsize=0) as p:
        try:
            for line in target:
                if not select.select([p.stdout], [], [], 5)[0]:
                    raise AssertionError((cmd, 'timeout', line))
                received = p.stdout.readline()
                if received != (line+'\n').encode():
                    raise AssertionError((cmd, answers, line, received))
                if line.startswith('ask '):
                    p.stdin.write((pending.pop(0)+'\n').encode())
            p.stdin.close()
            if p.wait(timeout=5) != 0 or pending or p.stdout.read() or p.stderr.read():
                raise AssertionError((cmd, 'incorrect finish'))
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()


def check_guided(gb, memory, rows, d, plans):
    model, live = HERE/'model.boy', d/'controller'
    run(gb, 'controller', '--memory', memory, live, model)
    impossible = replays = rejected = 0
    counts = {}
    for i, row in enumerate(rows):
        manifest, ticks, panel = row
        initial, ticks = starts(manifest), int(ticks)
        best = minimum(initial, ticks)
        source, binary = d/f'case{i}.boy', d/f'case{i}'
        live_cmd = [live, *row]
        if plans:
            run(gb, 'plan', '--memory', memory, source, model, '--', *row,
                status=3 if best is None else 0)
        if best is None:
            if run(*live_cmd, status=3) or source.exists():
                raise AssertionError((row, 'unexpected output'))
            impossible += 1
            continue
        counts[best] = counts.get(best, 0) + 1
        products = [live_cmd]
        if plans:
            if f'Worst observations {best},' not in source.read_text():
                raise AssertionError((row, 'misreported optimum'))
            run(gb, 'release', binary, source)
            products.append([binary])
        worst = 0
        for p in sorted(initial):
            answers, target = transcript(initial, ticks, tuple(map(int, panel)), p)
            worst = max(worst, len(answers))
            for cmd in products:
                execute(cmd, answers, target)
            replays += 1
        if worst != best:
            raise AssertionError((row, worst, best))
        if best:
            end = next(k for k, line in enumerate(target) if line.startswith('ask '))
            for cmd in products:
                for reply in ('', 'invalid\n'):
                    if run(*cmd, data=reply, status=2).splitlines() != target[:end+1]:
                        raise AssertionError((row, 'invalid answer accepted'))
                    rejected += 1
    print(len(rows), 'cases,', impossible, 'impossible,', len(rows)-impossible, 'feasible')
    print('minimum worst readings', dict(sorted(counts.items())))
    print('controller histories', replays, 'plan histories', replays if plans else 0,
          'EOF or unknown replies rejected', rejected)
    print('All observed actions, local ties, answers, deadlines and goals matched.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--goodboy', type=Path, default=Path(os.getenv('GOODBOY', 'build/goodboy')))
    parser.add_argument('--solver', type=Path, help='rule-specific executable producing a .boy policy')
    parser.add_argument('--memory', type=Path, help='run the public guided controller')
    parser.add_argument('--plans', action='store_true', help='also check each public guided plan')
    opt = parser.parse_args()
    if (opt.memory and opt.solver) or (opt.plans and not opt.memory):
        parser.error('use --solver alone, or --memory with optional --plans')
    gb = opt.goodboy.resolve()
    rows = list(cases())
    if (HERE/'cases.tsv').read_text() != ''.join('\t'.join(row)+'\n' for row in rows):
        raise AssertionError('changed input list')
    with tempfile.TemporaryDirectory(prefix='four-bin-') as scratch:
        d = Path(scratch)
        if opt.memory:
            return check_guided(gb, opt.memory.resolve(), rows, d, opt.plans)
        if opt.solver:
            synth = opt.solver.resolve()
        else:
            synth = d/'solver'
            model, library = HERE/'model.boy', gb.with_name('action.boy')
            shape = run(gb.with_name('goodboy-cc'), '--action-shape', library, model)
            (d/'shape.boy').write_text(shape)
            run(gb, 'release', synth, library, d/'shape.boy', model)
        programs, dispatch, checks = [], [], []
        for i, row in enumerate(rows):
            manifest, ticks, panel = row
            initial, ticks = starts(manifest), int(ticks)
            best = minimum(initial, ticks)
            body = run(synth, *row, status=3 if best is None else 0)
            if best is None:
                if body:
                    raise AssertionError((i, 'unexpected output'))
                continue
            if f'Worst observations {best},' not in body:
                raise AssertionError((i, best, body[:100]))
            programs.append(body.replace('fn main()',f'fn job{i}()',1))
            dispatch.append(f'if i=={i} {{ return job{i}(); }}')
            paths = [transcript(initial, ticks, tuple(map(int, panel)), p) for p in sorted(initial)]
            if max(len(a) for a, _ in paths) != best:
                raise AssertionError((i, 'wrong oracle maximum'))
            checks.append((i, paths))
        combo = programs + ['fn main() -> int { let i=parse(arg(0u));'] + dispatch + ['return 1; }']
        (d/'combo.boy').write_text('\n'.join(combo))
        run(gb, 'release', d/'combo', d/'combo.boy')
        replayed = 0
        for i, paths in checks:
            for answers, target in paths:
                actual = run(d/'combo', str(i), data=''.join(a+'\n' for a in answers))
                if actual.splitlines() != target:
                    raise AssertionError((i, answers, target, actual))
                replayed += 1
        print(len(rows), 'cases,', len(rows)-len(checks), 'impossible,',
              len(checks), 'plans,', replayed, 'native histories including local tie breaks')


if __name__ == '__main__':
    main()
