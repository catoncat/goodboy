"""Black-box oracle for Goodboy decide. No compiler imports or generated C."""
import argparse
import itertools as it
from functools import lru_cache
from pathlib import Path
import random
import subprocess
import tempfile


def worlds(n):
    return tuple(it.product((False, True), repeat=n))


def judge(n, probes, tables):
    # Inputs to this evaluator are concrete worlds, question costs and sets
    # of worlds licensing each result. A terminal '?' is always affordable.
    @lru_cache(None)
    def optimum(pool, available, budget):
        for label, licensed in tables:
            if all(w in licensed for w in pool):
                return len(pool), 0, label
        best = 0, 0, '?'
        for pos, name, fee in available:
            if fee > budget:
                continue
            branches = [tuple(w for w in pool if w[pos] == b) for b in (False, True)]
            assert all(branches)
            tail = tuple(p for p in available if p[0] != pos)
            children = [optimum(branch, tail, budget - fee) for branch in branches]
            hits = sum(child[0] for child in children)
            work = fee * len(pool) + sum(child[1] for child in children)
            if (hits, -work) > (best[0], -best[1]):
                best = hits, work, '?' + name
        return best

    @lru_cache(None)
    def visible(row):
        return tuple(w for w in worlds(n) if all(
            flag in (0, 3) or (flag == 2) == value for value, flag in zip(w, row)))

    def answer(row, budget):
        if any(v > 3 for v in row):
            return 0, 0, '?'
        available = tuple(p for p in probes if row[p[0]] == 0)
        return optimum(visible(row), available, min(15, budget))

    return answer


def telescope():
    # Independently classify every concrete equipment configuration.
    names = ['clear', 'locked', 'transient', 'lamp']
    qs = [(1, 'locked', 1), (3, 'lamp', 1), (0, 'clear', 2), (2, 'transient', 3)]
    license = {k: set() for k in ('burst', 'deep', 'align', 'flat', 'dark')}
    for w in worlds(len(names)):
        clear, locked, transient, lamp = w
        if not clear:
            job = 'flat' if lamp else 'dark'
        elif not locked:
            job = 'align'
        else:
            job = 'burst' if transient else 'deep'
        license[job].add(w)
    return judge(len(names), qs, list(license.items()))


def check_output(root, binary, module, records, tmp):
    # The compiler sees only the declarations and a generic snapshot reader.
    app = tmp / module.stem
    subprocess.run([binary, 'release', app, module], cwd=root, check=True, timeout=90)
    data = ''.join(' '.join(map(str, args)) + '\n' for args, _ in records)
    raw = subprocess.run([app], input=data, capture_output=True, text=True, timeout=20, check=True)
    lines = raw.stdout.splitlines()
    assert len(lines) == len(records), (len(lines), len(records))
    for got, (args, expected) in zip(lines, records):
        assert got == expected, (module.name, args, got, expected)
    return lines


def station(root, binary, tmp):
    oracle = telescope()
    valid = tuple(it.product(range(4), repeat=4))
    records = [(row + (seconds,), oracle(row, seconds)[2])
               for row in valid for seconds in (*range(16), 19, 4294967295)]
    for pos in range(4):
        for bad in [4, 4294967295]:
            row = [2] * 4
            row[pos] = bad
            records.append((tuple(row) + (12,), '?'))
    path = Path(__file__).resolve().with_name('observatory.boy')
    if not path.is_file():
        path = Path(__file__).resolve().parents[2] / 'examples' / 'observatory.boy'
    answers = check_output(root, binary, path, records, tmp)
    plan = {args: answer for (args, _), answer in zip(records, answers)}
    questions = {'?clear': (0, 2), '?locked': (1, 1), '?transient': (2, 3), '?lamp': (3, 1)}
    paths = 0
    for row in valid:
        possibilities = [w for w in worlds(4)
                         if all(v in (0, 3) or v == 1 + b for v, b in zip(row, w))]
        for budget in range(16):
            hits = work = 0
            for actual in possibilities:
                known = list(row)
                left = budget
                while True:
                    decision = plan[tuple(known) + (left,)]
                    if decision not in questions:
                        if decision != '?':
                            assert decision == oracle(tuple(1 + x for x in actual), 0)[2]
                            hits += 1
                        break
                    idx, cost = questions[decision]
                    assert not known[idx] and 0 < cost <= left
                    known[idx] = 1 + actual[idx]
                    left -= cost
                work += budget - left
                paths += 1
            assert (hits, work) == oracle(row, budget)[:2], (row, budget)
    print(f'observatory: {len(records)} next decisions, {paths} complete trajectories')
    for row in [(0, 0, 0, 0), (0, 0, 0, 3)]:
        for b in [2, 3, 6]:
            hits, cost, _ = oracle(row, b)
            print(*row, b, '->', plan[(*row, b)], f'coverage={hits}/16 cost={cost}')


def declaration(name, n, probes, actions):
    lines = [f'decide {name} {{']
    lines += [f'    fact x{i};' for i in range(n)]
    lines += [f'    ask x{i} cost {fee};' for i, fee in probes]
    lines += [f'    act a{i} when {expr};' for i, expr in enumerate(actions)]
    return '\n'.join(lines + ['}'])


def random_expr(rng, n, depth):
    # Produce source and semantics together. Boolean connectives are set ops.
    universe = frozenset(worlds(n))
    if depth == 0 or rng.randrange(5) == 0:
        k = rng.randrange(n)
        return f'x{k}', frozenset(w for w in universe if w[k])
    left, a = random_expr(rng, n, depth - 1)
    if rng.randrange(5) == 0:
        return f'!({left})', universe - a
    right, b = random_expr(rng, n, depth - 1)
    if rng.getrandbits(1):
        return f'({left} || {right})', a | b
    return f'({left} && {right})', a & b


def examples():
    # Every expression in the fixed fixtures has a truth set independent
    # of any implementation of the grammar.
    u = frozenset(worlds(1))
    x = frozenset(w for w in u if w[0])
    yield 1, [(0, 15)], [('x0', x), ('!x0', u-x)]
    yield 1, [], [('x0 || !x0', u), ('true', u)]
    yield 1, [(0, 1)], [('false', frozenset()), ('x0', x)]
    u = frozenset(worlds(2))
    both = frozenset(w for w in u if all(w))
    for order in [[(1, 1), (0, 1)], [(0, 1), (1, 1)], [(0, 3), (1, 1)]]:
        yield 2, order, [('x0 && x1', both), ('!(x0 && x1)', u-both)]
    same = frozenset(w for w in u if w[0] == w[1])
    yield 2, [(0, 8), (1, 8)], [('x0 && x1 || !x0 && !x1', same),
                                ('!x0 && x1 || x0 && !x1', u-same)]
    yield 2, [(0, 1), (1, 1)], [('false', frozenset())] * 10 + [
        ('!(!x0 || !x1)', both), ('true', u)]
    # Requesting x0 first is cheaper over all leaves, although its probe
    # appears last and all three questions cost one.
    u = frozenset(worlds(3))
    ok = frozenset(w for w in u if w[0] or (w[1] and w[2]))
    yield 3, [(1, 1), (2, 1), (0, 1)], [
        ('x0 || x1 && x2', ok), ('!x0 && (!x1 || !x2)', u-ok)]
    rng = random.Random(5789136)
    for k in range(12):
        n = 2 + (k % 3)
        order = rng.sample(range(n), rng.randrange(1, n + 1))
        qs = [(i, rng.randrange(1, 6)) for i in order]
        expr, allowed = random_expr(rng, n, 3)
        if k % 2:
            other = random_expr(rng, n, 2)
        else:
            other = (f'!({expr})', frozenset(worlds(n)) - allowed)
        yield n, qs, [(expr, allowed), other]
        # Same worlds under a different syntax, including unused atoms.
        yield n, qs, [(f'!(!({expr}) || (x0 && !x0))', allowed), other]
    for n in [5, 6]:
        u = frozenset(worlds(n))
        ok = frozenset(w for w in u if any(w[i] and not w[i+1] for i in range(n-1)))
        src = ' || '.join(f'(x{i} && !x{i+1})' for i in range(n-1))
        yield n, [(i, i + 1) for i in range(n)], [(src, ok), (f'!({src})', u-ok)]


def rules(root, binary, tmp):
    blocks = []
    calls = []
    records = []
    for i, (n, qs, choices) in enumerate(examples()):
        blocks.append(declaration(f'p{i}', n, qs, [text for text, _ in choices]))
        oracle = judge(n, [(j, f'x{j}', fee) for j, fee in qs],
                       [(f'a{a}', pool) for a, (_, pool) in enumerate(choices)])
        args = ', '.join(['number(s)'] * (n + 1))
        calls.append(f'if task == {i}u {{ print(p{i}({args})); continue; }}')
        for row in it.product(range(4), repeat=n):
            for b in ([0, 1, 3, 6, 12, 15, 16] if n >= 5 else [*range(16), 16, 32]):
                records.append(((i,) + row + (b,), oracle(row, b)[2]))
    source = '\n'.join(blocks) + """
fn number(s: Scanner) -> u32 {
    if s.next_token() != 256u { panic("number"); }
    return s.token_value();
}
fn main() {
    while true {
        let line = read_line();
        if eof() { break; }
        let s = scanner(line);
        let task = number(s);
""" + '\n'.join(calls) + """
        panic("unknown declaration");
    }
}
"""
    path = tmp / 'generated.boy'
    path.write_text(source)
    check_output(root, binary, path, records, tmp)
    print(f'generated: {len(blocks)} declarations, {len(records)} next decisions')


def reject(root, binary, tmp):
    ok = declaration('choice', 1, [(0, 1)], ['x0'])
    invalid = [ok.replace('cost 1', 'cost 0'),
               ok.replace('cost 1', 'cost 16'),
               ok.replace('ask x0', 'ask unknown'),
               ok.replace('when x0', 'when unknown'),
               ok.replace('fact x0;', 'fact x0; fact x0;'),
               declaration('choice', 1, [(0, 1), (0, 2)], ['x0']),
               declaration('choice', 0, [], ['true']),
               declaration('choice', 7, [], ['true']),
               declaration('choice', 1, [], ['x0'] * 13),
               ok.replace('when x0', 'when (x0 || )')]
    path = tmp / 'rejected.boy'
    def parse(source):
        path.write_text(source + '\nfn main() { print("ok"); }\n')
        return subprocess.run([binary, 'check', path], cwd=root, capture_output=True, timeout=5)
    assert parse(ok).returncode == 0
    for case in invalid:
        r = parse(case)
        assert r.returncode in (1, 2) and r.stderr, (case, r.returncode, r.stderr)
    print(f'invalid: {len(invalid)} rejected with diagnostics')


def main():
    if not __debug__:
        raise SystemExit('assertions required')
    ap = argparse.ArgumentParser()
    ap.add_argument('compiler', type=Path, nargs='?', default=Path('build/goodboy'))
    args = ap.parse_args()
    root = Path.cwd()
    binary = args.compiler.resolve()
    with tempfile.TemporaryDirectory(prefix='observatory-') as directory:
        tmp = Path(directory)
        station(root, binary, tmp)
        rules(root, binary, tmp)
        reject(root, binary, tmp)
    print('PASS')


if __name__ == '__main__':
    main()
