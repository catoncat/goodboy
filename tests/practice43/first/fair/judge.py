"""Independent nine-position feasibility oracle and native product replay."""
import argparse
from functools import lru_cache
from itertools import product
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
NAMES = ('flash', 'read-x', 'read-y', 'turn-x', 'turn-y', 'home-x', 'home-y', 'couple')
COST = (1, 1, 1, 1, 1, 4, 4, 1)
# Position i = 3*x+y. Three film tints are omitted in the oracle: tint never
# affects legality or the future mechanism, and flash permanently ends sensing.
VIEWS = {
    'sum': (0, 1, 2, 1, 2, 0, 2, 0, 1),
    'gap': (0, 2, 1, 1, 0, 2, 2, 1, 0),
    'x':   (0, 0, 0, 1, 1, 1, 2, 2, 2),
    'y':   (0, 1, 2, 0, 1, 2, 0, 1, 2),
}
MOTION = {
    3: (3, 4, 5, 6, 7, 8, 0, 1, 2),
    4: (1, 2, 0, 4, 5, 3, 7, 8, 6),
    5: (0, 1, 2, 0, 1, 2, 0, 1, 2),
    6: (0, 0, 0, 3, 3, 3, 6, 6, 6),
}
ALL = frozenset(range(9))
PREDICT = {'sum': {2: None, 3: None, 4: 2, 6: 2, 7: 1, 8: 0},
           'gap': {2: None, 3: 1, 4: 1, 6: 1, 7: 1, 8: 0}}


@lru_cache(None)
def branches(lens, possible, shutter, action):
    if action < 3:
        if shutter:
            return ()
        mapping = VIEWS[(lens, 'x', 'y')[action]]
        return tuple((v, frozenset(i for i in possible if mapping[i] == v))
                     for v in sorted({mapping[i] for i in possible}))
    if action == 7:
        # Any misaligned pair creates a permanent jam. No future action
        # reaches the goal, so rejecting this action is exact.
        return ((None, frozenset({0})),) if possible <= {0, 4, 8} else ()
    return ((None, frozenset(MOTION[action][i] for i in possible)),)


def choices(lens, possible, shutter, ticks, cap, order):
    for a in order:
        if ticks < COST[a] or (a < 3 and cap == 0):
            continue
        children = branches(lens, possible, shutter, a)
        if children and all(can(lens, child, shutter or a == 0, ticks - COST[a], cap - (a < 3))
                            for _, child in children):
            yield a


@lru_cache(None)
def can(lens, possible, shutter, ticks, cap):
    if possible == {0}:
        return True
    if ticks <= 0:
        return False
    return next(choices(lens, possible, shutter, ticks, cap, range(8)), None) is not None


@lru_cache(None)
def optimum(lens, possible, shutter, ticks, order):
    if possible == {0}:
        return 0, None
    for cap in range(ticks + 1):
        a = next(choices(lens, possible, shutter, ticks, cap, order), None)
        if a is not None:
            return cap, a
    return None, None


def script(lens, ticks, order, position, tint):
    possible, shutter, transcript, replies = ALL, False, [], []
    while possible != {0}:
        _, a = optimum(lens, possible, shutter, ticks, order)
        if a is None or ticks < COST[a]:
            raise AssertionError('oracle selected an invalid move')
        desc = dict(branches(lens, possible, shutter, a))
        if a < 3:
            transcript.append('ask ' + NAMES[a])
            obs = VIEWS[(lens, 'x', 'y')[a]][position]
            possible = desc[obs]
            replies.append(str(obs + (3 * tint if a == 0 else 0)))
            shutter = a == 0
        else:
            transcript.append('do ' + NAMES[a])
            position = 0 if a == 7 else MOTION[a][position]
            possible = desc[None]
        ticks -= COST[a]
        if position not in possible:
            raise AssertionError('lost a physically possible history')
    if position != 0:
        raise AssertionError('not at home')
    return replies, transcript + ['done']


def run(*args, stdin='', statuses=(0,)):
    p = subprocess.run(args, input=stdin, capture_output=True, text=True, timeout=30)
    if p.returncode not in statuses:
        raise AssertionError((args, p.returncode, p.stdout[:400], p.stderr[:400]))
    return p


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--synth', type=Path, help='prebuilt rule-specific solver that prints a plan')
    parser.add_argument('--goodboy', type=Path, default=Path(os.getenv('GOODBOY', 'build/goodboy')))
    opts = parser.parse_args()
    gb = opts.goodboy.resolve()
    rows = [line.split('\t') for line in (HERE/'cases.tsv').read_text().splitlines()]
    if len(rows) != 36 or len(set(map(tuple, rows))) != 36:
        raise AssertionError('missing inputs or duplicates')
    compiled, expected, blocked = [], [], 0
    with tempfile.TemporaryDirectory(prefix='gb-optics-') as tmp:
        d = Path(tmp)
        synth = opts.synth
        if synth is None:
            library = gb.with_name('action.boy')
            shape = run(gb.with_name('goodboy-cc'), '--action-shape', library, HERE/'model.boy')
            (d/'shape.boy').write_text(shape.stdout)
            synth = d/'synth'
            run(gb, 'release', synth, library, d/'shape.boy', HERE/'model.boy')
        for case in rows:
            lens, limit, digits = case
            ticks, order = int(limit), tuple(map(int, digits))
            best, _ = optimum(lens, ALL, False, ticks, order)
            if best != PREDICT[lens][ticks]:
                raise AssertionError((case, 'independent prediction mismatch', best))
            p = run(synth.resolve(), *case, statuses=(0,) if best is not None else (3,))
            if best is None:
                if p.stdout:
                    raise AssertionError((case, 'unexpected product'))
                blocked += 1
                continue
            k = len(compiled)
            if 'fn main()' not in p.stdout or f'Worst observations {best},' not in p.stdout:
                raise AssertionError((case, 'wrong declared cost or missing entry'))
            compiled.append(p.stdout.replace('fn main()', f'fn plan{k}()', 1))
            expected.append((lens, ticks, order, best))
        dispatch = ['fn main() -> int { let pick=parse(arg(0u));']
        dispatch += [f'if pick=={k} {{ return plan{k}(); }}' for k in range(len(compiled))]
        (d/'plans.boy').write_text('\n'.join(compiled + dispatch + ['return 1; }']))
        run(gb, 'release', d/'plans', d/'plans.boy')
        count = 0
        for k, (lens, ticks, order, best) in enumerate(expected):
            worst = 0
            for position, tint in product(range(9), range(3)):
                answers, target = script(lens, ticks, order, position, tint)
                p = run(d/'plans', str(k), stdin=''.join(v+'\n' for v in answers))
                if p.stdout.splitlines() != target:
                    raise AssertionError((k, position, tint, answers, target, p.stdout))
                count += 1
                worst = max(worst, len(answers))
            if worst != best:
                raise AssertionError((k, worst, best))
        print(f'{len(rows)} variants, {blocked} no guarantee, {len(compiled)} products, '
              f'{count} native replays including action-number tie breaks')


if __name__ == '__main__':
    main()
