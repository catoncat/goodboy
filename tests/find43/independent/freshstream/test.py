"""Run with python3 test.py /absolute/path/to/goodboy."""
from itertools import combinations
from pathlib import Path
import random
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
MASK = (1 << 32) - 1


def access(a, b, c, d):
    score = 0
    revoked = []
    kept = False
    for bit, penalty in [(1, 9), (2, 16), (4, 28)]:
        if not d & bit:
            continue
        count = int(bool(a & bit)) + int(bool(b & bit))
        if c & bit:
            score += (0, 3, 5)[count] * bit
            kept |= count == 2
        elif count:
            revoked.append(count)
            score += penalty
    if revoked and d >= 4:
        return 3 * score + 41 if 2 in revoked else 2 * score + 13
    return score + (19 if kept and a == d else 0)


def shuttle(a, b, c, d):
    if a == b or c == d:
        return 0
    legs = [y - x + 7 * (x > y) for x, y in ((a, b), (b, c), (c, d))]
    occupied = legs[0] + legs[2]
    empty = legs[1]
    cost = 90 * occupied + 55 * empty + 76 * sum((a > b, b > c, c > d))
    boarding = 240
    if b == c:
        boarding = 60 if a == d else 120
    elif occupied < empty:
        boarding += 90 + empty * 15
    elif a == c or b == d:
        boarding -= 35
    return (cost + boarding) * 1000


def chiller(a, b, c, d):
    heat = sum((a, b, b, c, c, d))
    points = -(-(heat ** 2) // 6)
    if c in (0, 1, 2) and min(b, d) > 2:
        jump = d - c
        return points + (17 + jump * 6 if a < 3 else 29 + (2 * jump) ** 2)
    if min(c, d - 1) >= 3:
        if b < 4 and heat < 23:
            return points + 65 + c * (d - 3)
        return 3 * points + 170
    if heat < 13:
        return 0
    return points - points // 2 if d < min(3, c) else points


CASES = [(access, 8), (shuttle, 7), (chiller, 6)]


def stream(mod):
    rng = random.Random(571203 + mod)
    yield '?'
    for cycle in range(5):
        yield '-'
        yield '-'
        for index in range(24):
            if index < 4 and cycle == 0:
                yield (0, MASK, 2**31, 2**31 - 1)[index]
            elif cycle == 1:
                yield (index % 3) * mod + 3
            elif cycle == 2:
                yield (index * 5 + index // 3) % mod
            else:
                yield rng.getrandbits(32)
        yield '?'
        yield from ['-'] * 9
        for _ in range(7):
            yield rng.getrandbits(32)
        yield from ['-'] * 22


def oracle(rate, mod):
    commands, answers, history = [], [], []
    peak = 0
    for op in stream(mod):
        if op == '-':
            if history:
                history.pop()
        elif op != '?':
            history.append(op % mod)
        if op != '?':
            commands.append(str(op))
        commands.append('?')
        answers.append(str(sum(rate(*row) for row in combinations(history, 4)) & MASK))
        peak = max(peak, len(history))
    if not (20 <= peak <= 35 and len(answers) >= 200 and not history):
        raise RuntimeError('invalid trace')
    return '\n'.join(commands) + '\n', answers


def main():
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_absolute():
        raise SystemExit('usage: python3 test.py /absolute/path/to/goodboy')
    with tempfile.TemporaryDirectory() as tmp:
        app = Path(tmp) / 'run'
        for rate, mod in CASES:
            name = rate.__name__
            data, expected = oracle(rate, mod)
            for mode in ('--explain', '--history=batch'):
                subprocess.run([sys.argv[1], 'release', app, mode, ROOT / (name + '.boy')],
                               check=True, timeout=90)
                proc = subprocess.run([app], input=data, text=True, stdout=subprocess.PIPE,
                                      check=True, timeout=20)
                actual = proc.stdout.splitlines()
                if len(actual) != len(expected):
                    raise AssertionError((name, mode, 'reading count', len(actual), len(expected)))
                for i, (seen, want) in enumerate(zip(actual, expected), 1):
                    if seen != want:
                        raise AssertionError((name, mode, 'reading', i, seen, want))
                app.unlink()
                print(name, mode, 'OK', len(actual))


if __name__ == '__main__':
    main()
