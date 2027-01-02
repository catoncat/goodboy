"""Native teacher, induction and prediction. Python is an independent referee.

From the repository root run python3 -B tests/refine43/law/native.py TEACHER.
"""
import argparse
import importlib.util
from pathlib import Path
import tempfile
from check import HERE, Query, invoke, train, verify


def shape(tree):
    """Keep all nodes and branch multiplicities, but anonymize reply identities."""
    if tree is None:
        return (1,)
    if not tree:
        return (0,)
    a, branches = tree
    return (a + 2, tuple(sorted((reply != 0, shape(child)) for reply, child in branches)))


def decode(tokens, width, depth=0):
    tag = next(tokens)
    if tag == 0:
        return ()
    if tag == 1 and depth == 0:
        return None
    assert depth < 64 and 2 <= tag < width + 2
    count = next(tokens)
    assert 1 <= count <= 64
    branches = []
    for i in range(count):
        reply = next(tokens)
        assert reply == i + 1 or (reply == 0 and count == 1)
        branches.append((reply, decode(tokens, width, depth + 1)))
    return tag - 2, tuple(branches)


def examples(judge, teacher, cases):
    rows, lessons = [], []
    for name, n, ticks, table, label in cases:
        width = len(table[0])
        raw = ''.join(str(x) for row in table for entry in row for x in entry)
        args = [str(n), str(width), str(ticks), str(len(table) - 1), raw, label]
        masks = list(judge.masks(width))
        lines = invoke(teacher, *args, data=''.join(m + '\n' for m in masks))
        assert len(lines) == len(masks), (name, len(lines), len(masks))
        old = judge.oracle(n, ticks, table, '1' * width)
        original = None
        for line, mask in zip(lines, masks):
            text, target = line.rsplit(None, 1)
            tokens = iter(map(int, text.split()))
            assert next(tokens) == width and tuple(next(tokens) for _ in mask) == tuple(map(int, mask))
            tree = decode(tokens, width)
            assert next(tokens, None) is None and shape(tree) == shape(old[1]), (name, mask, tree, old)
            # Every mask must carry the exact same old tree, including local numbering.
            if original is None:
                original = (tree,)
            assert original == (tree,), (name, mask)
            new = judge.oracle(n, ticks, table, mask)
            q = Query(name, mask, text, old, new)
            assert q.label == target, (name, mask, old, new, target)
            rows.append(q)
            # Do not substitute the Python oracle's tree or label here.
            lessons.append(line + '\n')
    return rows, ''.join(lessons)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('teacher', type=Path)
    parser.add_argument('--judge', type=Path, default=HERE.parent/'judge.py')
    parser.add_argument('--goodboy', type=Path, default=Path('build/goodboy'))
    parser.add_argument('--save', type=Path, help='exclusive new file for the learned rule')
    opts = parser.parse_args()
    if opts.save and (opts.save.exists() or opts.save.is_symlink()):
        parser.error('--save requires a new file')
    spec = importlib.util.spec_from_file_location('old_oracle', opts.judge)
    judge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(judge)
    teacher = opts.teacher.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix='gb-native-law-') as temp:
        exe = Path(temp)/'law'
        invoke(opts.goodboy.resolve(strict=True), 'release', exe, HERE/'law.boy')
        cases = list(judge.cases(80))
        rows, raw = examples(judge, teacher, cases)
        print('native teacher, checked complete anonymous trees and labels')
        rule = train(exe, rows, raw)
        verify(exe, rule, rows, 'training')
        frozen = HERE/'law.txt'
        if frozen.exists():
            assert frozen.read_text().strip() == rule, 'different rule from independent course'
        if opts.save:
            with opts.save.open('x') as f:
                print(rule, file=f)
        print('locked', rule, flush=True)
        all_cases = list(judge.cases(320))
        assert len(cases) == 80 and len(all_cases) == 320 and cases == all_cases[:80]
        rest, _ = examples(judge, teacher, all_cases[80:])
        verify(exe, rule, rest, 'native development replay')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('run without -O')
    main()
