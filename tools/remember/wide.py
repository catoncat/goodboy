"""Post-freeze control. Keep both hand-written recurrences and widen their scores.

Use widen(name, source) to build a control, or run this file for small,
untimed checks. No multi-gigabyte line is allocated or read.
"""
from importlib import import_module
from itertools import product
from pathlib import Path
import json
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
MOD = 1 << 32


def _once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f'expected exactly one occurrence of {before!r}')
    return text.replace(before, after)


def widen(name, source):
    """Change score storage, additions and final conversion only."""
    if name == 'optimum':
        changes = [('new u32[8u]', 'new int[8u]'),
                   ('work[i] = 0u;', 'work[i] = 0;'),
                   ('var best = 0u;', 'var best = 0;'),
                   ('+ (fees[a] - 48u)', '+ int(fees[a] - 48u)'),
                   ('print(show(best));', 'print(show(u32(best)));')]
    elif name == 'transfer':
        changes = [('var costA = 0u;', 'var costA = 0;'),
                   ('var costB = 0u;', 'var costB = 0;'),
                   ('print(show(costA));', 'print(show(u32(costA)));')]
        for row in ('rowA', 'rowB'):
            for endpoint in ('a', 'b'):
                amount = f'(travel[{row} + {endpoint}] - 48u)'
                changes.append(('+ ' + amount, '+ int' + amount))
    else:
        raise ValueError(f'no widened control for {name!r}')
    for old, new in changes:
        source = _once(source, old, new)
    return source


def _repeat(state, step, block, count):
    """Exactly sum whole cycles in the independent reference machine."""
    seen = {}
    score = done = 0
    while done < count:
        if state in seen:
            at, prior = seen[state]
            cycles = (count - done) // (done - at)
            if cycles:
                done += cycles * (done - at)
                score += cycles * (score - prior)
                continue
        seen[state] = done, score
        for x in block:
            state, amount = step(state, x)
            score += amount
        done += 1
    return score


def _last_step(name, text, wide):
    """Inject the exactly reachable pre-state, leaving the real update intact."""
    suffix = '' if wide else 'u'

    def seed(var, value):
        return f'var {var} = {value}{suffix};'

    if name == 'optimum':
        n = MOD//2 - 1
        # Before processing t=0, the last writes are at t=8,1,2,...,7.
        ring = '\n        '.join(
            f'work[{i}u] = {4*((n-(i or 8)+1)//2)}{suffix};' for i in range(8))
        text = _once(text, 'each i in 8u { work[i] = 0' + suffix + '; }', ring)
        text = _once(text, seed('best', 0), seed('best', MOD-4))
        return text, b'1\n'
    text = _once(text, 'var rowB = 0u;', 'var rowB = 4u;')
    text = _once(text, seed('costA', 0), seed('costA', MOD-4))
    text = _once(text, seed('costB', 0), seed('costB', MOD-2))
    return text, b'5\n'


def _run(folder, source, inputs, expected):
    src, exe = folder/'audit.boy', folder/'audit'
    src.write_text(source)
    subprocess.run([ROOT/'build/goodboy', 'release', exe, src], check=True)
    got = subprocess.run([exe], input=inputs, stdout=subprocess.PIPE, check=True).stdout
    if got != expected:
        raise ValueError(('Goodboy output differs', got[:80], expected[:80]))


def _check(name, folder):
    package = (__package__ + '.') if __package__ else ''
    k, query, start, step, old, sample, _ = import_module(package+'holdouts.'+name).make()
    frozen = json.loads((ROOT/'evidence/memory'/f'revision-{name}.json').read_bytes())
    assert frozen['build']['ordinary']['text'] == old
    new = widen(name, old)
    if name == 'optimum':
        pattern, times, exact, broken = (1,), MOD//2-1, MOD, MOD-4
        for n in range(65):
            assert query(pattern*n) == 4*((n+1)//2)
        assert 4*((times+1)//2) == exact
    else:
        pattern, times, exact, broken = (0, 5), (MOD-4)//6+1, MOD-2, 1
        for m in range(33):
            assert query(pattern*m + (0,)) == 6*m
            assert query(pattern*(m+1)) == 6*m+2
        assert 6*(times-1)+2 == exact
    assert _repeat(start, step, pattern, times) == exact

    words = [word for n in range(5) for word in product(range(k), repeat=n)]
    words.extend(tuple(sample(7123+n, n, mode)) for mode in range(3)
                 for n in (0, 1, 2, 13, 91, 1001))
    inputs = b''.join(bytes(48+x for x in w)+b'\n' for w in words)
    expected = bytearray()
    for w in words:
        actual = query(w)
        assert _repeat(start, step, w, 1) == actual
        expected.extend(f'{actual % MOD}\n'.encode())
    for wide, source in ((False, old), (True, new)):
        _run(folder, source, inputs, expected)
        driver, last = _last_step(name, source, wide)
        _run(folder, driver, last, f'{exact % MOD if wide else broken}\n'.encode())
    print(f'{name}  short lines {len(words)}  logical length {times*len(pattern)}  '
          f'exact {exact}  low32 {exact % MOD}  final update old {broken}  int {exact % MOD}')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    with tempfile.TemporaryDirectory(prefix='gb-wide-check-') as work:
        for name in ('optimum', 'transfer'):
            _check(name, Path(work))
