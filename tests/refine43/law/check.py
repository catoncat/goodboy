"""Generate old-table counterfactuals and independently check native predictions."""
import argparse
from collections import Counter
from dataclasses import dataclass
import importlib.util
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def flatten(tree):
    if tree is None:
        yield 1
    elif not tree:
        yield 0
    else:
        action, children = tree
        yield action + 2
        yield len(children)
        for reply, child in children:
            yield reply
            yield from flatten(child)


@dataclass
class Query:
    case: str
    mask: str
    text: str
    old: tuple
    new: tuple

    @property
    def label(self):
        return str(int(self.old == self.new))


def generate(judge, cases):
    for name, n, ticks, table, _ in cases:
        width = len(table[0])
        original = judge.oracle(n, ticks, table, '1' * width)
        prefix = ' '.join(map(str, flatten(original[1])))
        for mask in judge.masks(width):
            target = judge.oracle(n, ticks, table, mask)
            yield Query(name, mask, f'{width} {" ".join(mask)} {prefix}', original, target)


def invoke(*args, data='', code=0):
    p = subprocess.run(args, input=data, text=True, capture_output=True, timeout=60)
    if p.returncode != code:
        raise AssertionError((args, p.returncode, p.stderr[:500]))
    return p.stdout.splitlines()


def answers(exe, rule, rows):
    output = invoke(exe, 'predict', rule, data=''.join(r.text + '\n' for r in rows))
    assert len(output) == len(rows) and set(output) <= {'0', '1'}
    return output


def train(exe, rows, data=None):
    if data is None:
        data = ''.join(r.text + ' ' + r.label + '\n' for r in rows)
    log = invoke(exe, 'learn', data=data)
    history = []
    for i in range(0, len(log), 2):
        op, rule, a, b = log[i].split()
        print(log[i], log[i+1])
        if op == 'fit':
            assert int(b) == len(rows) and i + 2 == len(log)
            assert answers(exe, rule, history) == [r.label for r in history]
            return rule
        assert op == 'reject'
        row = rows[int(a)]
        got = answers(exe, rule, [*history, row])
        assert got[:-1] == [r.label for r in history] and got[-1] != row.label
        print(' counterexample', row.case, row.mask, 'predicted', got[-1], 'actual', row.label,
              'worst questions', row.old[0], '->', row.new[0])
        history.append(row)
    raise AssertionError('no fitted rule')


def verify(exe, rule, rows, title):
    output = answers(exe, rule, rows)
    stats = Counter()
    for row, got in zip(rows, output):
        if got != row.label:
            raise AssertionError((title, row.case, row.mask, got, row.old, row.new))
        stats['same' if got == '1' else 'different'] += 1
        if row.old != row.new and row.old[0] == row.new[0]:
            stats['same-cost-change'] += 1
            if row.old[1][0] == row.new[1][0]:
                stats['same-cost-and-start-change'] += 1
        if row.old[1] is None:
            stats['initially-impossible'] += 1
        if row.old[1] and '0' in row.mask:
            stats['nonempty-tree-and-drop-same' if got == '1' else 'nonempty-tree-and-drop-change'] += 1
    print(title, len({row.case for row in rows}), 'tables', len(rows), 'queries', dict(stats))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--judge', type=Path, default=HERE.parent/'judge.py')
    parser.add_argument('--export', type=Path, help='save a new, decimal rule file')
    parser.add_argument('--train-only', action='store_true')
    opts = parser.parse_args()
    spec = importlib.util.spec_from_file_location('old_oracle', opts.judge)
    judge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(judge)
    with tempfile.TemporaryDirectory(prefix='gb-law-') as temp:
        exe = Path(temp)/'law'
        invoke('build/goodboy', 'release', exe, HERE/'law.boy')
        rows = list(generate(judge, judge.cases(80)))
        rule = train(exe, rows)
        verify(exe, rule, rows, 'training')
        frozen = HERE/'law.txt'
        if frozen.exists():
            assert frozen.read_text().strip() == rule, 'different rule from frozen training run'
        if opts.export:
            with opts.export.open('x') as f:
                print(rule, file=f)
        # Contradictory lessons must exhaust the grammar, not publish a rule.
        conflict = ''.join(rows[0].text + ' ' + y + '\n' for y in ('0', '1'))
        assert invoke(exe, 'learn', data=conflict, code=3)[-1] == 'no consistent program'
        assert not invoke(exe, 'predict', rule, data=rows[0].text + ' 1\n', code=2)
        print('inconsistent teacher and label leakage rejected')
        if opts.train_only:
            return
        old = list(judge.cases(320))
        assert old[:80] == list(judge.cases(80))
        rest = list(generate(judge, old[80:]))
        verify(exe, rule, rest, 'development replay')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('run without -O')
    main()
