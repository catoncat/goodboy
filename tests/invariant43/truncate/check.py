"""Use only the old course. python3 -B check.py ROOT MODEL > course-check.txt"""
import itertools
import subprocess
import sys
from collections import Counter, deque
from hashlib import sha256
from pathlib import Path


def unpack(line):
    n, m, *cells = map(int, line.split())
    return ([cells[k*n:(k+1)*n] for k in range(m)],
            [(i, v) for i,v in enumerate(cells[-n:]) if v != n])


def first(line):
    # Independent plain BFS over every initial position, including wildcards.
    moves, goals = unpack(line)
    v = tuple(range(len(moves[0])))
    todo = deque([(v, '')])
    seen = {v}
    while todo:
        v, prefix = todo.popleft()
        if all(v[i] == t for i,t in goals):
            return prefix or '_'
        for a, row in enumerate(moves):
            child = tuple(row[i] for i in v)
            if child not in seen:
                seen.add(child)
                if len(seen) > 60_000:
                    raise RuntimeError('old course exceeds independent optimality check')
                todo.append((child, prefix + chr(97+a)))
    raise RuntimeError('old course unexpectedly has a negative task')


def trajectory(moves, start, word):
    path = [start]
    for ch in word:
        path.append(moves[ord(ch)-97][path[-1]])
    return path


def direct(world, word):
    moves, goals = world
    return all(trajectory(moves, i, word)[-1] == target for i,target in goals)


def illustrate(x, y, marker, shortest):
    # Exhaust each literal prefix, no state merging or equivalent-class reuse.
    a, b = unpack(x), unpack(y)
    alphabet = 'abcdefghijkl'[:len(a[0])]
    earlier, eligible, first_yes = 0, 0, None
    for k in range(len(marker)+1):
        for letters in itertools.product(alphabet, repeat=k):
            word = ''.join(letters)
            yes, alt = direct(a, word), direct(b, word)
            if word == marker:
                assert yes != alt and first_yes == shortest
                print('first_separator', word, 'before', int(yes), 'after', int(alt),
                      'all_earlier_shortlex_words', earlier)
                moves, goals = b if yes else a
                for start,t in goals:
                    path = trajectory(moves, start, marker)
                    if path[-1] != t:
                        print('failed_start', start, 'want',t, 'actual',path[-1],
                              'before_path', *trajectory(a[0], start, marker),
                              'after_path', *trajectory(b[0], start, marker))
                return
            assert yes == alt, word
            earlier += 1
            if yes:
                eligible += 1
                if first_yes is None:
                    first_yes = word or '_'
        print('through_length', k, 'identical', earlier,
              'accepted_by_both', eligible, 'shortest', first_yes or 'none')
    raise AssertionError('separator missing')


def main(root, model):
    sys.path.insert(0, str(root/'tests/invariant43'))
    from proof import prove, accepts
    source = (root/'tests/experience43/course.txt').read_bytes()
    assert sha256(source).hexdigest() == '3bd1a7ee849527706407a1bad61c2572a3aef89a7e2fbbbfd7e64f898e79247a'
    rows = source.decode('ascii').splitlines()
    assert len(rows) == 100
    best = [first(line) for line in rows]
    candidates = []
    print('course',len(rows),'budget_per_pair',60_000)
    for depth in (0,1,2,64):
        raw = subprocess.check_output([model, 'edit', str(depth)], input=source, timeout=60)
        edited = raw.decode('ascii').splitlines()
        assert len(rows) == len(edited)
        print('edit',depth,'output_sha256',sha256(raw).hexdigest())
        stats, hist = Counter(), Counter()
        print('row\tverdict\twork\told_best\tbest_equal\told_hit\tnew_hit')
        for i, (x, y, optimum) in enumerate(zip(rows, edited, best), 1):
            v, work = prove(x, y, 60_000)
            hit = new = '.'
            if v == '=':
                stats['equal'] += 1
                equal = 'yes'
            elif v == '?':
                stats['unknown'] += 1
                equal = '?'
            else:
                stats['different'] += 1
                hit, new = int(accepts(x, v)), int(accepts(y, v))
                assert hit != new
                size = 0 if v == '_' else len(v)
                hist[size] += 1
                # The old optimum remains first iff every word up through
                # it agrees, i.e. the least separator comes strictly later.
                nopt = 0 if optimum == '_' else len(optimum)
                same = (nopt, optimum) < (size, v)
                equal = 'yes' if same else 'no'
                stats['different_but_same_best' if same else 'changed_best'] += 1
                if same:
                    assert accepts(y, optimum)
                    m = int(x.split()[1])
                    if sum(m**j for j in range(size+1)) <= 100_000:
                        candidates.append((size,depth,i,x,y,v,optimum))
            print(i,v,work,optimum,equal,hit,new,sep='\t')
        print('summary', depth, *(f'{k}={stats[k]}' for k in
              ('equal','different','unknown','changed_best','different_but_same_best')))
        print('separator_lengths', sorted(hist.items()))
    size,depth,i,x,y,v,optimum = max(candidates)
    print('posthoc_example', 'edit',depth, 'row',i, 'shortest',optimum,
          'separator_length',size)
    print('input',x)
    print('edited',y)
    illustrate(x, y, v, optimum)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv)!=3:
        raise SystemExit('python3 -B check.py ROOT MODEL')
    main(*[Path(s).resolve() for s in sys.argv[1:]])
