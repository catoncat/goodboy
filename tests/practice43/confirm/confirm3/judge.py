"""Independent test of every hidden pickup pair and every canonical next action."""
import argparse
from collections import defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import os
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parent
OFFICE = 5
DESKS = ((1, 0), (2, 1), (0, 2), (1, 3), (3, 3), (0, 0))
PAIRS = tuple(combinations(range(5), 2))
ACTIONS = ('A', 'B', 'C', 'D', 'E', 'close', 'floor', 'series', 'read')
VIEWS = {'floor': (1, 1, 0, 0, 0), 'series': (1, 1, 1, 2, 3)}
START = (PAIRS, frozenset(), OFFICE, frozenset(VIEWS))


def distance(x, y):
    return sum(abs(a-b) for a, b in zip(DESKS[x], DESKS[y]))


def choices(node, fee, local=True):
    """Actions with cost, observation indicator, map from replies to children."""
    possible, visited, location, displays = node
    for j in range(5):
        if j not in visited:
            next_views = frozenset(['read']) if local else frozenset()
            after = possible, visited | {j}, j, next_views
            yield ACTIONS[j], fee+distance(location, j), False, {'': after}
    if location != OFFICE and all(set(pair) <= visited for pair in possible):
        yield 'close', distance(location, OFFICE), False, {'': None}
    for name in displays:
        if name == 'read':
            marks = tuple(int(i in (location, (location+1) % 5)) for i in range(5))
        else:
            marks = VIEWS[name]
        groups = defaultdict(list)
        for pair in possible:
            groups[str(sum(marks[j] for j in pair))].append(pair)
        if len(groups) > 1:
            # A one-answer display neither moves nor unlocks anything. Removing
            # it would strictly reduce the number of queries with no penalty.
            parts = {answer: (tuple(subset), visited, location, displays-{name})
                     for answer, subset in groups.items()}
            yield name, 1, True, parts


def judge(fee, local=True):
    @lru_cache(None)
    def finish(node, allowance):
        if node is None:
            return 0
        if allowance < 0:
            return 10000
        results = []
        for _, cost, ask, parts in choices(node, fee, local):
            if ask and not allowance:
                continue
            results.append(cost+max(finish(other, allowance-ask) for other in parts.values()))
        return min(results, default=10000)

    # Two queries before leaving, one in each room, rooms cannot repeat.
    thresholds = [finish(START, k) for k in range(8)]

    def transcript(deadline, style, truth):
        order = ACTIONS if style == 'base' else ACTIONS[::-1]
        node, remaining, questions = START, deadline, 0
        dialogue, inputs = [], []
        while node is not None:
            allowance = next(k for k in range(8) if finish(node, k) <= remaining)
            options = sorted(choices(node, fee, local), key=lambda item: order.index(item[0]))
            for name, cost, ask, parts in options:
                if ask and not allowance:
                    continue
                if cost + max(finish(other, allowance-ask) for other in parts.values()) <= remaining:
                    break
            else:
                raise AssertionError('no feasible move')
            remaining -= cost
            if ask:
                questions += 1
                dialogue.append('ask ' + name)
                reply = next(answer for answer, child in parts.items() if truth in child[0])
                inputs.append(reply)
                node = parts[reply]
            else:
                dialogue.append('do ' + name)
                node = parts['']
        dialogue.append('done')
        return ''.join(s+'\n' for s in inputs), ''.join(s+'\n' for s in dialogue), questions

    return thresholds, transcript


def command(args, *, data='', code=0, cwd):
    result = subprocess.run(args, cwd=cwd, input=data, text=True,
                            capture_output=True, timeout=60)
    if result.returncode != code:
        raise AssertionError((args, code, result))
    return result.stdout


def prefixes(replies, expected):
    """A failure must stop exactly at the unanswered question."""
    answered = ''
    lines = ''
    inputs = iter(replies.splitlines(keepends=True))
    for line in expected.splitlines(keepends=True):
        lines += line
        if line.startswith('ask '):
            yield answered, lines
            answered += next(inputs)
    assert answered == replies


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('goodboy', type=Path, nargs='?',
                        default=Path(os.environ.get('GOODBOY', 'build/goodboy')))
    parser.add_argument('memory', type=Path, nargs='?',
                        default=Path('evidence/practice43/revised/course.mem'))
    args = parser.parse_args()
    tool = args.goodboy.resolve(strict=True)
    memory = args.memory.resolve(strict=True)
    filename = ROOT/'cases.tsv'
    cases = [line.split('\t') for line in filename.read_text().splitlines()]
    tables = {}
    for fee in sorted({int(fields[0]) for fields in cases}):
        thresholds, play = judge(fee)
        without = judge(fee, False)[0]
        tables[fee] = thresholds, play
        print('fee', fee, 'deadlines with 0..7 queries', thresholds, 'without read', without)
    total = failed = rejected = products = 0
    model = ROOT/'model.boy'
    with tempfile.TemporaryDirectory(prefix='gb-visit-') as temp:
        exe = Path(temp)/'controller'
        command([tool, 'controller', '--memory', memory, exe, model], cwd=temp)
        for fields in cases:
            fee, limit, style = fields
            thresholds, play = tables[int(fee)]
            best = next((k for k, t in enumerate(thresholds) if t <= int(limit)), None)
            live = [exe, *fields]
            with tempfile.TemporaryDirectory(dir=temp) as current:
                src, app = Path(current)/'route.boy', Path(current)/'route'
                plan = [tool, 'plan', '--memory', memory, src, model, '--', *fields]
                if best is None:
                    assert command(plan, code=3, cwd=current) == ''
                    assert not os.path.lexists(src), fields
                    assert command(live, code=3, cwd=current) == '', fields
                    failed += 1
                    continue
                command(plan, cwd=current)
                assert f'Worst observations {best},' in src.read_text(), fields
                # Build with the emitted file only. No model, memory or hidden
                # pair is provided to the finished route.
                command([tool, 'release', app, src], cwd=current)
                products += 1
                worst = 0
                negative = {}
                for pair in PAIRS:
                    answers, expected, count = play(int(limit), style, pair)
                    for target in ([app], live):
                        received = command(target, data=answers, cwd=current)
                        assert received == expected, (fields, pair, target, expected, received)
                    for data, trace in prefixes(answers, expected):
                        assert negative.setdefault(data, trace) == trace
                    total += 1
                    worst = max(worst, count)
                assert worst == best
                for data, trace in negative.items():
                    for bad in ('', 'invalid\n'):
                        for target in ([app], live):
                            received = command(target, data=data+bad, code=2, cwd=current)
                            assert received == trace, (fields, data, bad, target, trace, received)
                        rejected += 1
    print(len(cases), 'cases,', failed, 'without guaranteed plan,', products, 'standalone products')
    print(total, 'canonical plays and', rejected,
          'EOF/invalid replies verified for each of plan --memory and controller --memory')


if __name__ == '__main__':
    run()
