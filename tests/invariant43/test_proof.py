"""Low-cost independent checks; run python3 -B test_proof.py."""
from collections import Counter, deque
from itertools import product
from math import factorial
from random import Random
from proof import accepts, prove


def world(actions, goals):
    return ' '.join(map(str,[len(goals),len(actions)] + sum(map(list,actions),[]) + list(goals)))


def unpack(line):
    n,m,*entries=map(int,line.split())
    return [entries[i*n:i*n+n] for i in range(m)], entries[-n:]


def direct(x,y,limit=100000):
    # Independent enumerator. All columns, including unconstrained starts.
    a,p=unpack(x)
    b,q=unpack(y)
    def ok(v,t):
        return all(u==len(t) or v[i]==u for i,u in enumerate(t))
    def move(s,f):
        return tuple(f[i] for i in s)
    pair=(tuple(range(len(p))),tuple(range(len(q))))
    check={pair}
    todo=deque([(pair,'')])
    while todo:
        (l,r),word=todo.popleft()
        if ok(l,p)!=ok(r,q):
            return word or '_'
        for i in range(len(a)):
            nxt=(move(l,a[i]),move(r,b[i]))
            if nxt not in check:
                if len(check)==limit:
                    raise AssertionError('independent oracle exceeded guard')
                check.add(nxt)
                todo.append((nxt,word+chr(97+i)))
    return '='


def verify(s,t,cap=60000):
    expected=direct(s,t)
    given,count=prove(s,t,cap)
    assert given==expected and 1<=count<=cap,(s,t,expected,given,count)
    if given!='=':
        assert accepts(s,given)!=accepts(t,given)
    return given


def tiny():
    states=[world((ops[:2],ops[2:]),g) for ops in product(range(2),repeat=4)
            for g in product(range(3),repeat=2)]
    counts=Counter()
    for i,(s,t) in enumerate(product(states,repeat=2)):
        result=verify(s,t)
        counts['equal' if result=='=' else 'empty' if result=='_' else 'word']+=1
        cap=i%8
        limited,used=prove(s,t,cap)
        assert limited in (result,'?') and 0 <= used <= cap
        if limited=='?':
            assert used==cap
    print('two states, two actions, all ordered pairs',sum(counts.values()),dict(counts))


def mixed():
    rng=Random(58911)
    counts=Counter()
    def generate(n,m):
        return world([[rng.randrange(n) for _ in range(n)] for _ in range(m)],
                     [rng.randrange(n+1) for _ in range(n)])
    for j in range(1000):
        n,m=rng.randrange(2,5),rng.randrange(2,5)
        s=generate(n,m)
        a,g=unpack(s)
        if j%4==0:
            t=generate(rng.randrange(2,5),m)
        elif j%4==1:
            # Complete relabelling.
            rename=rng.sample(range(n),n)+[n]
            order=sorted(range(n),key=rename.__getitem__)
            t=world([[rename[f[k]] for k in order] for f in a],[rename[g[k]] for k in order])
        elif j%4==2:
            a[rng.randrange(m)][rng.randrange(n)]=rng.randrange(n)
            t=world(a,g)
        else:
            g[rng.randrange(n)]=n
            t=world(a,g)
        r=verify(s,t)
        counts['equal' if r=='=' else 'empty' if r=='_' else 'word']+=1
        assert prove(t,s)[0]==r
    print('variable shapes, relabelling, cell and constraint edits',sum(counts.values()),dict(counts))


def edge():
    # The same shortest solution can coexist with different future languages.
    unit=world([[0,1],[0,1]],[0,2])
    weaker=world([[0,1],[1,0]],[0,2])
    assert accepts(unit,'_') and accepts(weaker,'_')
    assert verify(unit,weaker)=='b'
    assert prove(unit,weaker,0)==('?',0) and prove(unit,weaker,1)==('?',1)
    # A prefix search limited to 16 (or 17) cannot detect this difference.
    n=20
    advance=list(range(1,n))+[n-1]
    left=world([advance,list(range(n))],[18]+[n]*(n-1))
    right=world([advance,list(range(n))],[19]+[n]*(n-1))
    assert verify(left,right)=='a'*18
    # Simple x => y with no reverse implication, plus different cardinalities.
    f=[[1,1,2],[0,1,2]]
    assert verify(world(f,[1,1,3]),world(f,[1,3,3]))=='='
    assert verify(world(f,[1,3,3]),world([[1,1],[0,1]],[1,2]))=='='
    # x and y are each satisfiable but their conjunction is empty.
    assert verify(world([[0,1],[1,0]],[1,1]),world([[0,1],[0,1]],[1,2]))=='='
    # Construct two huge isomorphic actions. Rotation and a transposition
    # generate all permutations, and all columns of the first are required.
    n=12
    moves=[list(range(1,n))+[0],[1,0]+list(range(2,n))]
    target=list(range(n))
    s=world(moves,target)
    t=world([[n-1-f[n-1-i] for i in range(n)] for f in moves],target)
    answer,work=prove(s,t)
    assert answer=='=' and work==2*n*n+1
    print('unbounded witness length',18,'first world full images',factorial(n),'certificate work',work)
    for bad in ['2 2 0 0 0 0 2 3','3 2 1',world([[0,1],[0,1],[0,1]],[0,1])]:
        try:
            prove(unit,bad)
        except ValueError:
            pass
        else:
            raise AssertionError('malformed or mismatched alphabet')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    tiny()
    mixed()
    edge()
