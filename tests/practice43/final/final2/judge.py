"""Exact independent judge for four misrouted displays.

A set of possible original wirings never changes under a swap. Only the
permutation from current sockets to original sockets changes. Between reads
there are just 24 possible permutations, regardless of the number of swaps.
"""
import argparse
from functools import lru_cache
from itertools import permutations
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parent
PERMS = tuple(permutations(range(4)))
N = len(PERMS)
ALL = (1 << N) - 1
ACTIONS = ('swap12', 'swap23', 'swap34', 'total', 'lamps', 'preview')
INF = 1000


def reorder(original, layout):
    return tuple(original[i] for i in layout)


def distance(start, dest):
    # Minimum number of adjacent transpositions.
    indexes = [start.index(i) for i in dest]
    return sum(a > b for i, a in enumerate(indexes) for b in indexes[i+1:])


def composite(layout, choice):
    after = list(layout)
    after[choice], after[choice+1] = after[choice+1], after[choice]
    return PERMS.index(tuple(after))


DIST = tuple(tuple(distance(a, b) for b in PERMS) for a in PERMS)
NEXT = tuple(tuple(composite(a, i) for i in range(3)) for a in PERMS)
HOME = tuple(PERMS.index(tuple(a.index(i) for i in range(4))) for a in PERMS)


def build_partitions():
    parts = []
    for layout in PERMS:
        reads = [{}, {}, {}]
        for index, initial in enumerate(PERMS):
            shown = reorder(initial, layout)
            marks = ''.join('Y' if i==j else 'N' for i, j in enumerate(shown))
            thumb = ''.join('ABCD'[i] for i in shown[:2])
            for source, reply in zip(reads, (str(marks.count('Y')), marks, thumb)):
                source[reply] = source.get(reply, 0) | (1 << index)
        parts.append(reads)
    return parts


READS = build_partitions()


@lru_cache(None)
def branches(group, pos, sensor):
    return tuple((word, group & indexes) for word, indexes in READS[pos][sensor].items()
                 if group & indexes)


def judge(lamps, preview):
    fees = (1, lamps, preview)

    @lru_cache(None)
    def timing(group, allowance):
        # Return a vector with one entry per current permutation, measured in
        # ticks. -1 removes the query limit to certify impossible deadlines.
        if group & (group-1) == 0:
            return DIST[HOME[group.bit_length()-1]]
        if allowance == 0:
            return (INF,) * N
        rest = max(-1, allowance-1)
        choices = []
        for pos in range(N):
            best = INF
            for sensor, cost in enumerate(fees):
                answers = branches(group, pos, sensor)
                if len(answers) < 2:
                    continue
                total = cost + max(timing(g, rest)[pos] for _, g in answers)
                best = min(best, total)
            if best < INF:
                choices.append((pos, best))
        return tuple(min((row[i]+fee for i, fee in choices), default=INF)
                     for row in DIST)

    def minimum(group, pos, remaining):
        if timing(group, -1)[pos] > remaining:
            return None
        return next(i for i in range(N) if timing(group, i)[pos] <= remaining)

    def play(deadline, style, truth):
        order = range(6) if style == 'local' else range(5, -1, -1)
        group, pos, ticks = ALL, 0, deadline
        inputs, lines = [], []
        while not (group == 1 << truth and HOME[truth] == pos):
            allowance = minimum(group, pos, ticks)
            assert allowance is not None
            for act in order:
                if act < 3:
                    after = NEXT[pos][act]
                    if timing(group, allowance)[after] + 1 <= ticks:
                        lines.append('do ' + ACTIONS[act])
                        pos, ticks = after, ticks-1
                        break
                elif allowance:
                    sensor = act-3
                    reply_set = branches(group, pos, sensor)
                    cost = fees[sensor]
                    if max(timing(g, allowance-1)[pos] for _, g in reply_set) + cost <= ticks:
                        lines.append('ask ' + ACTIONS[act])
                        word, group = next((w, g) for w, g in reply_set if g & (1 << truth))
                        inputs.append(word)
                        ticks -= cost
                        break
            else:
                raise AssertionError('no admissible next move')
        assert reorder(PERMS[truth], PERMS[pos]) == PERMS[0] and ticks >= 0
        lines.append('done')
        return inputs, lines

    return timing, minimum, play


def encode(words):
    return ''.join(item+'\n' for item in words)


def checked(cmd, cwd, answers=(), code=0):
    p = subprocess.run(cmd, cwd=cwd, text=True, input=encode(answers),
                       capture_output=True, timeout=60)
    if p.returncode != code:
        raise AssertionError((cmd, answers, code, p))
    return p.stdout


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('goodboy', nargs='?', default='build/goodboy', type=Path)
    parser.add_argument('memory', nargs='?', type=Path)
    args = parser.parse_args()
    tool = args.goodboy.resolve(strict=True)
    memory = [] if args.memory is None else ['--memory', args.memory.resolve(strict=True)]
    rows = [line.split('\t') for line in (ROOT/'cases.tsv').read_text().splitlines()]
    tables = {}
    for fees in sorted({(int(row[0]), int(row[1])) for row in rows}):
        timing, minimum, play = judge(*fees)
        tables[fees] = minimum, play
        thresholds = [timing(ALL, k)[0] for k in (0, 1, 2, 3, 4, -1)]
        print(fees, 'minimum ticks with 0..4 queries and unlimited',
              [t if t < INF else None for t in thresholds])
    model = ROOT/'model.boy'
    solved = impossible = runs = bad_inputs = 0
    with tempfile.TemporaryDirectory(prefix='display-judge-') as folder:
        controller = Path(folder)/'live'
        checked([tool, 'controller', *memory, controller, model], folder)
        for fields in rows:
            lamp, preview, limit, style = fields
            minimum, play = tables[int(lamp), int(preview)]
            best = minimum(ALL, 0, int(limit))
            live = [controller, *fields]
            with tempfile.TemporaryDirectory(dir=folder) as scratch:
                src, app = Path(scratch)/'policy.boy', Path(scratch)/'policy'
                plan = [tool, 'plan', *memory, src, model, '--', *fields]
                if best is None:
                    if checked(plan, scratch, code=3) or src.exists() or src.is_symlink():
                        raise AssertionError(('unexpected product', fields))
                    if checked(live, scratch, code=3):
                        raise AssertionError(('unexpected action', fields))
                    impossible += 1
                    continue
                checked(plan, scratch)
                assert f'Worst observations {best},' in src.read_text(), fields
                checked([tool, 'release', app, src], scratch)
                solved += 1
                worst = 0
                prefixes = {}
                for truth in range(N):
                    inputs, expected = play(int(limit), style, truth)
                    worst = max(worst, len(inputs))
                    for target in ([app], live):
                        result = checked(target, scratch, inputs)
                        assert result == encode(expected), (fields, truth, target, expected, result)
                    count = 0
                    for j, command in enumerate(expected):
                        if command.startswith('ask '):
                            prefix, trace = tuple(inputs[:count]), encode(expected[:j+1])
                            if prefixes.setdefault(prefix, trace) != trace:
                                raise AssertionError('different moves with the same public history')
                            count += 1
                    runs += 1
                assert worst == best, fields
                for answers, expected in prefixes.items():
                    for extra in ((), ('invalid',)):
                        for target in ([app], live):
                            got = checked(target, scratch, answers+extra, code=2)
                            assert got == expected, (fields, target, answers, extra, got, expected)
                        bad_inputs += 1
    print(len(rows), 'cases,', solved, 'products,', impossible, 'no guaranteed plan,',
          runs, 'full replays and', bad_inputs, 'EOF/invalid replies each for plan and controller')


if __name__ == '__main__':
    run()
