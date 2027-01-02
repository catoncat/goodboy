"""Generate paired carousel worlds. Only the original is sent to the oracle."""
import os
import sys
from itertools import combinations
from pathlib import Path

here=Path(__file__).resolve().parent
roots=[Path(os.environ.get('ROOT','.')), *here.parents, Path.home()/'Documents/ChatGPT/racce']
root=next(r for r in roots if (r/'tests/experience43/judge.py').is_file())
sys.path.insert(0,str(root/'tests/experience43'))
from judge import reference

# Number of slots, sample pool size, and oriented rotary paths on each fixture.
fixtures=[
    (5, 2, [(0,1,2), (2,3,4), (0,2,4)]),
    (6, 3, [(0,1,3), (1,2,4), (3,4,5), (0,3,5)]),
    (6, 2, [(0,1,2,3), (2,3,4,5), (0,2,5)]),
    (7, 3, [(0,1,2), (2,3,4), (4,5,6), (1,3,5), (0,3,6)]),
    (7, 2, [(0,1,3,5), (2,4,5,6), (6,1,2), (0,2,4)]),
    (8, 3, [(0,1,2,3), (4,5,6,7), (1,5,6,2), (0,3,7,4), (2,3,5)]),
]

def rotation(n,path):
    p=list(range(n))
    for a,b in zip(path,path[1:]+path[:1]):
        p[a]=b
    return p

def goals(n):
    yield list(reversed(range(n)))
    yield list(range(2,n))+[0,1]
    yield list(range(0,n,2))+list(range(1,n,2))
    yield [n-1,*range(1,n-1),0]

def table(actions,goal):
    n=len(goal)
    assert 2<=n<=64 and all(sorted(x)==list(range(n)) for x in actions)
    return ' '.join(map(str,[n,len(actions), *sum(actions,[]),*goal]))

def pool_basis(n,pools):
    # Keep tests that distinguish the largest number of remaining slot pairs.
    same=set(combinations(range(n),2))
    chosen=[]
    while same:
        pool=max(pools,key=lambda p:sum((i in p)!=(j in p) for i,j in same))
        left={(i,j) for i,j in same if (i in pool)==(j in pool)}
        assert len(left)<len(same)
        chosen.append(pool)
        same=left
    return chosen

def worlds():
    for n,k,paths in fixtures:
        rotations=[rotation(n,path) for path in paths]
        pools=list(combinations(range(n),k))
        idx={p:i for i,p in enumerate(pools)}
        tests=pool_basis(n,pools)
        assert len({tuple(i in p for p in tests) for i in range(n)})==n
        def lift(perm):
            return [idx[tuple(sorted(perm[i] for i in pool))] for pool in pools]
        lifted=[lift(r) for r in rotations]
        for target in goals(n):
            assert sorted(target)==list(range(n))
            expected=lift(target)
            goal=[v if p in tests else len(pools) for p,v in zip(pools,expected)]
            yield table(rotations,target),table(lifted,goal)

def main():
    assert __debug__
    clean,paired=map(list,zip(*worlds()))
    assert len(set(clean))==len(set(paired))==24
    answers=[reference(s) for s in clean]
    unresolved=[i+1 for i,w in enumerate(answers) if w=='?']
    if unresolved:
        raise RuntimeError(f'unresolved reference rows {unresolved}')
    assert '-' in answers and any(w!='-' for w in answers)
    for filename,records in [('cases',clean),('pairs',paired),('answers',answers)]:
        (here/(filename+'.txt')).write_text('\n'.join(records)+'\n')
    print(len(clean))

if __name__=='__main__':
    main()
