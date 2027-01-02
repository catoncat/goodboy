import functools, itertools, random, subprocess, sys
rng=random.Random(17773)
def oracle(n,actions,probes,raw):
    # Directly construct every observation's list of worlds. A return
    # value counts certified worlds, oracle expenses and a recommended move.
    complete=tuple(range(2**n))
    @functools.lru_cache(None)
    def solve(live,can,limit):
        for i,a in enumerate(actions,1):
            if all(a>>t&1 for t in live): return len(live),0,i
        ways=[(0,0,0)]
        for f,c in probes:
            if c>limit or f not in can: continue
            children=[]
            for answer in (0,1):
                part=tuple(w for w in live if (w>>f)&1==answer)
                children.append(solve(part, can-{f},limit-c))
            a,b=children
            ways.append((a[0]+b[0],a[1]+b[1]+c*len(live),16+f))
        return max(ways,key=lambda item:(item[0],-item[1]))
    seen=0
    for values in itertools.product(range(4), repeat=n):
        permitted=tuple(w for w in complete if all(k in (0,3) or k-1==((w>>f)&1) for f,k in enumerate(values)))
        can=frozenset(f for f,c in probes if values[f]==0)
        ix=sum(k*4**f for f,k in enumerate(values))
        for budget in range(16):
            wanted=solve(permitted,can,budget)[2]
            actual=raw[ix+budget*4**n]
            assert actual==wanted,(n,actions,probes,values,budget,actual,wanted)
            seen+=1
    solve.cache_clear()
    return seen
def run(n,a,q):
    description=' '.join([str(n),str(len(a)),str(len(q)),*[format(k,'x') for k in a],*[str(k) for kv in q for k in kv]])
    data=subprocess.check_output([sys.argv[1]],input=(description+'\n').encode())
    assert len(data)==16*4**n
    return oracle(n,a,q,data)
cases=[
  (1,[0],[(0,1)]),(1,[1,2],[(0,1)]),(1,[1,2,3],[(0,15)]),
  (2,[0b0110,0b1001],[(1,2),(0,2)]),
  (2,[0b0001],[(0,4),(1,1)]),
  (3,[0b11111100,0b00001111,0b00110011],[(0,1),(1,3),(2,2)]),
  (6,[1<<63, (1<<63)-1],[(i,1) for i in reversed(range(6))]),
  (6,[0]*11+[(1<<64)-1],[]),
  (6,[1, 1<<63, 0xff00ff00ff00ff00],[(2,1),(4,2),(5,7),(3,1),(1,1),(0,1)]),
]
for n,m in ((1,7),(2,12),(3,15),(4,8),(5,3),(6,1)):
    for _ in range(m):
        facts=rng.sample(range(n),rng.randrange(n+1))
        a=[rng.getrandbits(2**n) for x in range(rng.randrange(1,13))]
        q=[(f,rng.randrange(1,16)) for f in facts]
        cases.append((n,a,q))
print('OK',len(cases),'contracts,',sum(run(*t) for t in cases),'states and budgets')
