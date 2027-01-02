"""Check the delivered freshB transition tables directly. No generator or model.

Usage: python3 -B check.py ROOT [--timing]
ROOT can be a repository root or the directory containing cases.txt and pairs.txt.
Standard output is deterministic. Optional process observations go to stderr.
"""
import argparse
from collections import deque
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter, process_time

LIMIT = 60_000


def parse(text):
    n, m, *data = map(int, text.split())
    if not (2 <= n <= 64 and 2 <= m <= 12 and len(data) == n*(m+1)):
        raise ValueError('invalid dimensions')
    if not all(0 <= x < n for x in data[:-n]) or not all(0 <= x <= n for x in data[-n:]):
        raise ValueError('invalid target or successor')
    return [bytes(data[j:j+n]) for j in range(0, m*n, n)], data[-n:]


def common_blocks(left, right):
    # A component of the unlabelled undirected union is forward closed in
    # both machines. Only cancel components with identical full local data.
    a, ga = left
    b, gb = right
    if len(a) != len(b):
        raise ValueError('different action alphabets')
    if len(ga) != len(gb):
        return []
    n = len(ga)
    adjacent = [set() for _ in ga]
    for row in a+b:
        for i, v in enumerate(row):
            adjacent[i].add(v)
            adjacent[v].add(i)
    untouched = set(range(n))
    blocks = []
    while untouched:
        pending = [min(untouched)]
        component = set(pending)
        while pending:
            node = pending.pop()
            for v in adjacent[node] - component:
                component.add(v)
                pending.append(v)
        untouched.difference_update(component)
        if all(ga[i] == gb[i] and all(x[i] == y[i] for x,y in zip(a,b))
               for i in component):
            clauses = tuple(i for i in sorted(component) if ga[i] != n)
            if clauses:
                blocks.append(clauses)
    return sorted(blocks, key=lambda block: (-len(block),block))


def closure(left, right, omit, cap):
    # Compare all words starting from the specified joint tuple, no depth limit.
    # Counts represent actual unique vectors and individual paired actions.
    if cap < 1:
        return '?', 0, 0
    def machine(side):
        maps, goal = side
        src = bytes(i for i,v in enumerate(goal) if v != len(goal) and i not in omit)
        return tuple(row.ljust(256, b'\0') for row in maps), src, bytes(goal[i] for i in src)
    moves, x, target = machine(left)
    other, y, expected = machine(right)
    rules = tuple(zip(moves,other))
    todo = deque([(x,y)])
    visited = {(x,y)}
    edges = 0
    while todo:
        u, v = todo.popleft()
        if (u == target) != (v == expected):
            return '!', len(visited), edges
        for row, row2 in rules:
            edges += 1
            pair = (u.translate(row),v.translate(row2))
            if pair in visited:
                continue
            if len(visited) >= cap:
                return '?', len(visited), edges
            todo.append(pair)
            visited.add(pair)
    return '=', len(visited), edges


def verify(x, y, cap=LIMIT):
    left, right = parse(x), parse(y)
    blocks = common_blocks(left, right)
    omitted = blocks[0] if blocks else ()
    status, nodes, edges = closure(left, right, omitted, cap)
    # Equivalence of residuals implies equivalence when both are conjoined
    # with the same condition. Inequivalence does not have that property.
    if omitted and status == '!':
        status, extra, links = closure(left, right, (), cap-nodes)
        return status, nodes+extra, edges+links, len(omitted), 1
    return status, nodes, edges, len(omitted), 0


def controls():
    # A shared parity constraint masks a discrepancy on odd words. Restoring
    # it proves equality. Changing one more edge makes "aa" distinguish them.
    x = '4 2 1 0 2 3 1 0 2 3 0 4 2 4'
    y = '4 2 1 0 3 2 1 0 3 2 0 4 2 4'
    z = '4 2 1 0 3 3 1 0 3 2 0 4 2 4'
    assert closure(parse(x),parse(y),(0,),LIMIT)[0] == '!'
    result = verify(x,y)
    assert result[0] == '=' and result[-1] == 1
    assert verify(x,z)[0] == '!'
    assert verify(x,y,2)[0] == '?'
    assert verify(x,y,0)[0] == '?'
    assert verify(x, x[:-1]+'2')[0] == '!'


def run(root,timing=False):
    begin_wall, begin_cpu = perf_counter(), process_time()
    controls()
    if (root/'tests/invariant43/freshB').is_dir():
        root = root/'tests/invariant43/freshB'
    elif (root/'freshB').is_dir():
        root = root/'freshB'
    sources = []
    for name in ('cases.txt','pairs.txt'):
        raw = (root/name).read_bytes()
        print(name,sha256(raw).hexdigest())
        sources.append(raw.decode('ascii').splitlines())
    if len(sources[0]) != len(sources[1]) or not sources[0]:
        raise ValueError('unpaired or empty inputs')
    print('case status removed_clauses joint_states joint_action_steps restored')
    counts, steps = [], []
    dropped = restored = equal = 0
    for i,(x,y) in enumerate(zip(*sources),1):
        status,nodes,edges,size,again = verify(x,y)
        print(i,status,size,nodes,edges,again)
        counts.append(nodes)
        steps.append(edges)
        dropped += size
        restored += again
        equal += status == '='
    print('pairs',len(counts),'proved',equal,'removed',dropped,'restored',restored)
    print('joint_states',sum(counts),'largest',max(counts),'cap_per_pair',LIMIT)
    print('joint_action_steps',sum(steps),'largest',max(steps))
    print('controls masked_difference genuine_difference empty_word zero_cap short_cap passed')
    if timing:
        import resource
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        unit = 1 if sys.platform == 'darwin' else 1024
        print(f'elapsed_ms {(perf_counter()-begin_wall)*1e3:.3f} '
              f'cpu_ms {(process_time()-begin_cpu)*1e3:.3f} '
              f'process_peak_rss_bytes {rss*unit}',file=sys.stderr)
    if equal != len(counts):
        raise SystemExit(1)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Python assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--timing', action='store_true')
    args = parser.parse_args()
    run(args.root,args.timing)
