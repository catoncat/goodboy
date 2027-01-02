"""Independent minimax-time oracle using reverse shortest paths."""
import argparse
from collections import Counter, defaultdict
from heapq import heapify, heappop, heappush
from math import inf
from pathlib import Path
import subprocess
import tempfile


BASE = Path(__file__).resolve().parent
COMMANDS = ('balance', 'weigh', 'feed', 'drain', 'deliver', 'return')
COST = (1, 1, 2, 2, 1, 1)


def step(a, b, goal, current, move):
    x, y = current
    if move < 2:
        delta = x-y if move == 0 else x+y-goal
        return current, 'equal' if not delta else ('above' if delta > 0 else 'below')
    if move == 2:
        for _ in range(2):
            if x < a:
                x += 1
    if move == 3:
        for _ in range(2):
            if y:
                y -= 1
    if move == 4:
        while x and y < b:
            x, y = x-1, y+1
    if move == 5:
        while y and x < a:
            x, y = x+1, y-1
    return (x, y), ''


class Oracle:
    def __init__(self, a, b, minimum, goal):
        self.initial = tuple((i, j) for i in range(a+1) for j in range(b+1)
                             if i+j in range(minimum, minimum+3))
        assert 2 <= len(self.initial) <= 24
        self.target = (0, goal)
        self.machine = (a, b, goal)

        # Build a time-independent graph of possible sets. Position 0 is the
        # initial set. Each silent step contributes a reversed weighted edge.
        root = frozenset(self.initial)
        order = [root]
        ids = {root: 0}
        incoming = defaultdict(list)
        self.actions = []
        terminal = []
        for i, possibilities in enumerate(order):
            row = []
            self.actions.append(row)
            if possibilities == {self.target}:
                terminal.append(i)
                continue
            for move in range(len(COMMANDS)):
                groups = defaultdict(set)
                for state in possibilities:
                    dest, answer = step(*self.machine, state, move)
                    groups[answer].add(dest)
                parts = {}
                for answer, states in groups.items():
                    key = frozenset(states)
                    if key not in ids:
                        ids[key] = len(order)
                        order.append(key)
                    parts[answer] = ids[key]
                row.append(parts)
                if move >= 2:
                    incoming[parts['']].append((i, COST[move]))

        # For each number of allowed reads, seed solved states at time zero.
        # A read leads to the previous layer, where all answer costs are known.
        # Dijkstra then adds any finite prefix of silent moves before it.
        self.times = []
        while True:
            times = [inf] * len(order)
            for i in terminal:
                times[i] = 0
            if self.times:
                previous = self.times[-1]
                for i, row in enumerate(self.actions):
                    for move, outcomes in enumerate(row[:2]):
                        worst = max(previous[j] for j in outcomes.values())
                        times[i] = min(times[i], COST[move]+worst)
            queue = [(t, i) for i, t in enumerate(times) if t < inf]
            heapify(queue)
            while queue:
                time, i = heappop(queue)
                if times[i] != time:
                    continue
                for j, cost in incoming[i]:
                    if time+cost < times[j]:
                        times[j] = time+cost
                        heappush(queue, (time+cost, j))
            if self.times and self.times[-1] == times:
                break
            self.times.append(times)

    def minimum_queries(self, node, remaining):
        return next((k for k, vector in enumerate(self.times)
                     if vector[node] <= remaining), None)

    def expected(self, start, deadline):
        node, remaining, current = 0, deadline, start
        commands, inputs = [], []
        while self.actions[node]:
            allowance = self.minimum_queries(node, remaining)
            assert allowance is not None
            for action, branches in enumerate(self.actions[node]):
                rest = allowance-int(action < 2)
                if rest < 0:
                    continue
                if all(self.times[rest][dest] <= remaining-COST[action]
                       for dest in branches.values()):
                    break
            else:
                raise AssertionError('no admissible step')
            current, reply = step(*self.machine, current, action)
            if reply:
                commands.append('ask ' + COMMANDS[action])
                inputs.append(reply)
            else:
                commands.append('do ' + COMMANDS[action])
            node = branches[reply]
            remaining -= COST[action]
        assert current == self.target and remaining >= 0
        commands.append('done')
        return commands, inputs


def lines(seq):
    return ''.join(s+'\n' for s in seq)


def check(controller, fields, replies, commands, code):
    result = subprocess.run([controller, *fields], input=lines(replies), text=True,
                            capture_output=True, timeout=10)
    if result.returncode != code or result.stdout != lines(commands):
        raise AssertionError((fields, replies, code, commands, result))


def compile_plan(tool, options, fields, k, out):
    src = out/'plan.boy'
    app = out/'route'
    cmd = [tool, 'plan', *options, src, BASE/'model.boy', '--', *fields]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=out, timeout=60)
    if k is None:
        if p.returncode != 3 or p.stdout or src.exists() or src.is_symlink():
            raise AssertionError(('unexpected negative result', fields, p))
        return None
    if p.returncode or not src.is_file():
        raise AssertionError(('missing product', fields, p))
    assert f'Worst observations {k},' in src.read_text(), fields
    # Only the emitted source is available to the compiler. No initial
    # state, model or experience file is passed to the finished executable.
    subprocess.run([tool, 'release', app, src], check=True, cwd=out, timeout=60)
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tool', type=Path)
    parser.add_argument('memory', type=Path, nargs='?')
    parser.add_argument('--plans', action='store_true',
                        help='compile every standalone plan instead of sampling')
    args = parser.parse_args()
    tool = args.tool.resolve(strict=True)
    options = [] if args.memory is None else ['--memory', args.memory.resolve(strict=True)]
    cases = [row.split('\t') for row in (BASE/'cases.tsv').read_text().splitlines()]
    settings = dict.fromkeys(tuple(map(int, row[:4])) for row in cases)
    oracles = {}
    for key in settings:
        oracle = oracles[key] = Oracle(*key)
        times = [v[0] for v in oracle.times]
        print(key, 'worlds', len(oracle.initial), 'deadlines at 0/1/2 reads, unrestricted',
              [times[min(i, len(times)-1)] for i in range(3)], times[-1])
    counts = Counter()
    runs = rejected = 0
    products = refusals = standalone_runs = standalone_rejected = 0
    sampled = set()
    with tempfile.TemporaryDirectory(prefix='gb-water-') as temp:
        exe = Path(temp)/'control'
        subprocess.run([tool, 'controller', *options, exe, BASE/'model.boy'],
                       check=True, timeout=60, cwd=temp)
        for index, fields in enumerate(cases):
            oracle = oracles[tuple(map(int, fields[:4]))]
            deadline = int(fields[4])
            k = oracle.minimum_queries(0, deadline)
            counts[k] += 1
            # With memory, sample one case per optimal read count plus
            # distinct refusals for short horizons and invariant failures.
            category = (k, oracle.times[-1][0] == inf)
            app = None
            if args.plans or (options and category not in sampled):
                sampled.add(category)
                out = Path(temp)/str(index)
                out.mkdir()
                app = compile_plan(tool, options, fields, k, out)
                if app is None:
                    refusals += 1
                else:
                    products += 1
            if k is None:
                check(exe, fields, [], [], 3)
                continue
            worst = 0
            errors = {}
            for initial in oracle.initial:
                commands, replies = oracle.expected(initial, deadline)
                check(exe, fields, replies, commands, 0)
                if app:
                    check(app, [], replies, commands, 0)
                    standalone_runs += 1
                worst = max(worst, len(replies))
                prompts = 0
                for j, line in enumerate(commands):
                    if line.startswith('ask '):
                        prefix = tuple(replies[:prompts])
                        visible = commands[:j+1]
                        if errors.setdefault(prefix, visible) != visible:
                            raise AssertionError('different actions under identical observations')
                        prompts += 1
                runs += 1
            assert worst == k
            for prefix, commands in errors.items():
                for bad in ((), ('invalid',)):
                    check(exe, fields, prefix+bad, commands, 2)
                    if app:
                        check(app, [], prefix+bad, commands, 2)
                        standalone_rejected += 1
                    rejected += 1
            if app:
                app.unlink()
                (app.parent/'plan.boy').unlink()
    print('cases', len(cases), 'min worst reads', dict(counts))
    print('controller full replays', runs, 'EOF or invalid replies', rejected)
    if sampled:
        print('plan products', products, 'refusals', refusals, 'full replays',
              standalone_runs, 'EOF or invalid replies', standalone_rejected)


if __name__ == '__main__':
    main()
