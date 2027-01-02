"""Post hoc question-order ablation for the telescope. Python is the referee."""
from functools import lru_cache
from itertools import permutations, product
from pathlib import Path
import subprocess
import sys
from check import telescope, worlds

oracle = telescope()
fees = (2, 1, 3, 1)
names = ('clear', 'locked', 'transient', 'lamp')
labels = {w: oracle(tuple(1 + x for x in w), 0)[2] for w in worlds(4)}
assert '?' not in labels.values()


@lru_cache(None)
def inspect(row):
    compatible = [w for w in worlds(4)
                  if all(v in (0, 3) or v == 1 + x for x, v in zip(w, row))]
    relevant = {i for i in range(4) if row[i] == 0 and any(
        labels[w] != labels[w[:i] + (not w[i],) + w[i+1:]] for w in compatible)}
    actions = {labels[w] for w in compatible}
    return next(iter(actions)) if len(actions) == 1 else '?', relevant


def run(ask, start, budget):
    hits = work = 0
    for w in worlds(4):
        known = start
        left = budget
        while True:
            answer = ask(known, left)
            if answer == '?':
                break
            if not answer.startswith('?'):
                assert answer == labels[w]
                hits += 1
                break
            probe = names.index(answer[1:])
            assert known[probe] == 0 and fees[probe] <= left
            left -= fees[probe]
            known = known[:probe] + (1 + w[probe],) + known[probe+1:]
        work += budget - left
    return hits, work


def fixed(order):
    def ask(row, time):
        # Give each baseline a perfect detector of irrelevant observations,
        # certain answers and situations in which even one answer is impossible.
        action, relevant = inspect(row)
        if action != '?' or not oracle(row, time)[0]:
            return action
        i = next(i for i in order if i in relevant and fees[i] <= time)
        return '?' + names[i]
    return ask


def compiled():
    here = Path(__file__).resolve()
    path = here.with_name('observatory.boy')
    if not path.is_file():
        path = here.parents[2] / 'examples' / 'observatory.boy'
    compiler = Path(sys.argv[1] if len(sys.argv) > 1 else 'build/goodboy').resolve()
    records = [(row, b) for row in product(range(4), repeat=4) for b in range(7)]
    data = ''.join(' '.join(map(str, (*row, b))) + '\n' for row, b in records)
    output = subprocess.run([compiler, 'run', path], text=True, input=data,
                            capture_output=True, timeout=30, check=True).stdout.splitlines()
    assert len(output) == len(records)
    table = dict(zip(records, output))
    return lambda row, left: table[row, left]


def main():
    if not __debug__:
        raise SystemExit('assertions required')
    program = compiled()
    for lamp in [3, 0]:
        start = (0, 0, 0, lamp)
        for budgets in [(3,), (6,), (3, 6)]:
            def score(method):
                rows = [run(method, start, b) for b in budgets]
                return tuple(map(sum, zip(*rows)))
            scores = [(score(fixed(o)), o) for o in permutations(range(4))]
            best, order = min(scores, key=lambda e: (-e[0][0], e[0][1]))
            actual = score(program)
            assert (actual[0], -actual[1]) >= (best[0], -best[1])
            print('lamp', lamp, 'budget', *budgets, 'compiled', *actual,
                  'best fixed', *best, 'order', *(names[i] for i in order))


if __name__ == '__main__':
    main()
