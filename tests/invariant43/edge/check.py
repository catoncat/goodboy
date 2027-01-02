"""Independent small-world audit. python3 -B check.py MODEL

The model only receives ordinary numeric worlds. The checker explores the exact
reachable tuples of specified origins without a depth bound. It also tests pairs
of worlds by checking acceptance after every common continuation.
"""
from collections import deque
from itertools import product
from pathlib import Path
from random import Random
from subprocess import check_output
import sys

RULES = (0, 124, 167, 338, 456, 413)
LIMITS = (50_000, 2_000_000)


def encode(rows, wants):
    n = len(rows[0])
    return ' '.join(map(str, [n, len(rows)] + sum(rows, []) +
                       [wants.get(i, n) for i in range(n)]))


def automaton(line):
    n, m, *cells = map(int, line.split())
    assert len(cells) == (m+1)*n and 2 <= n <= 64 and 2 <= m <= 12
    moves = [bytes(cells[i*n:i*n+n]).ljust(256, b'\0') for i in range(m)]
    goals = cells[-n:]
    seed = bytes(i for i in range(n) if goals[i] != n)
    return moves, seed, bytes(goals[i] for i in seed)


def first(*lines):
    """One input: first accepted word. Two: first separating word. None: closure."""
    machines = list(map(automaton, lines))
    seed = tuple(start for _, start, _ in machines)
    assert len({len(ops) for ops, _, _ in machines}) == 1
    actions = list(zip(*(ops for ops, _, _ in machines)))
    todo = deque([(seed, '')])
    seen = {seed}
    while todo:
        state, word = todo.popleft()
        if sum(v == a[2] for v, a in zip(state, machines)) == 1:
            return word or '_'
        for j, ops in enumerate(actions):
            dst = tuple(v.translate(op) for v, op in zip(state, ops))
            if dst not in seen:
                assert len(seen) < 20_000, 'fixture too large for exact certification'
                seen.add(dst)
                todo.append((dst, word + chr(97+j)))
    return None


def chain(distance, variant):
    # Only a,b enter the two corridors. c advances. At the last junction,
    # variant 1 rewires an irrelevant edge and variant 2 changes acceptance.
    rows = [list(range(64)) for _ in range(3)]
    rows[0][0], rows[1][0] = 1, 33
    for i in range(distance-1):
        rows[2][1+i] = 2+i
        rows[2][33+i] = 34+i
    rows[2][distance] = (31, 1, 63)[variant]
    rows[2][32+distance] = 63
    return encode(rows, {0:63})


def examples():
    # All 16 two-letter, two-state machines and all nine partial target maps.
    for j, vals in enumerate(product(range(2), repeat=4)):
        for k, goals in enumerate(product(range(3), repeat=2)):
            yield f'tiny-{j}-{k}', encode([list(vals[:2]),list(vals[2:])], dict(enumerate(goals)))
    for n in (3, 31, 32, 33, 48, 63, 64):
        ident = list(range(n))
        plus = [(x+1)%n for x in ident]
        minus = [(x-1)%n for x in ident]
        rows = [ident, plus, minus]
        yield f'free-{n}', encode(rows,{})
        yield f'identity-{n}', encode(rows,dict(enumerate(ident)))
        yield f'all-{n}', encode(rows,dict(enumerate(plus)))
        yield f'last-{n}', encode(rows,{n-1:0})
        # Every requirement is reachable alone. No word can meet them together.
        yield f'conflict-{n}', encode([[0]*n,[n-1]*n],{i:(0 if i else n-1) for i in ident})
    for lo in (0, 1, 30, 31):
        hi = lo+32
        rows = [[lo]*64, [hi]*64, list(range(64))]
        yield f'alias-{lo}', encode(rows, {lo:hi, hi:lo})
        yield f'high-{lo}', encode(rows, {hi:lo, lo:lo})
    yield 'last-action', encode([list(range(64))]*11+[[63]*64],{i:63 for i in range(64)})
    for d in (1, 7, 14, 15, 16, 29):
        a, b, c = [chain(d,i) for i in range(3)]
        assert first(a,b) is None
        assert first(a,c) == 'a'+'c'*d
        assert first(a) == 'b'+'c'*d and first(c) == 'a'+'c'*d
        for i, line in enumerate((a,b,c)):
            yield f'corridor-{d}-{i}', line

    # Hidden twin machines. Both copies must reach the same terminal.
    # Arbitrary redirections to either twin leave all goals unchanged. Make
    # sure this is really true by exhausting the reachable product, not by
    # relying on how the generator was written.
    rng = Random(620119)
    for j in range(12):
        rows = [[rng.randrange(6) for _ in range(6)] for __ in range(3)]
        def twins(index):
            def target(x):
                return x if x == 5 else x + 32*(rng.randrange(2) if index else 0)
            lifted = [[target(row[i % 32]) if i % 32 < 6 else i for i in range(64)]
                      for row in rows]
            return encode(lifted, {0:5, 32:5, 1:5, 33:5, 3:5, 35:5})
        a, b = twins(0), twins(1)
        assert first(a,b) is None
        yield f'twins-{j}-0',a
        yield f'twins-{j}-1',b


def main(model):
    cases = list(examples())
    gold = [first(q) or '-' for _, q in cases]
    data = ''.join(q+'\n' for _,q in cases)
    assert len(cases) == 230 and gold.count('-') == 44 and sum(len(w)>16 for w in gold) == 6
    print('inputs', len(cases),'exact no',gold.count('-'),'longer than 16',sum(len(w)>16 for w in gold),
          'equal pairs',18,'separating lengths',2,8,15,16,17,30)
    for cap in LIMITS:
        for rule in RULES:
            records = check_output([model,str(rule),str(cap)],input=data,text=True,timeout=15).splitlines()
            assert len(records) == len(cases)
            unknown = []
            for (name,line), expect, record in zip(cases, gold, records):
                word, reads, tries, calls, trace = record.split()
                assert 0 <= int(reads) <= cap and int(tries)>=0 and int(calls)>=0, (name,record)
                if word == '?':
                    assert len(expect) > 16, (name,rule,cap,'unexpected abstention',record)
                    unknown.append(name)
                    continue
                assert word == expect, (name,rule,cap,expect,record,line)
                assert len(word) <= 16, (name,record)
            print(cap,rule,'exact',len(gold)-len(unknown),'unknown beyond horizon',len(unknown))


if __name__ == '__main__':
    if len(sys.argv)!=2 or not __debug__:
        raise SystemExit('python3 -B check.py MODEL')
    main(Path(sys.argv[1]).resolve())
