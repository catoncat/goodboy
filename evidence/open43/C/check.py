import sys,time,random,resource,importlib
start=time.process_time()
p=importlib.import_module(sys.argv[1] if len(sys.argv)>1 else 'policy')
print('import ms',round((time.process_time()-start)*1000,2))
def cases(seed):
    r=random.Random(seed)
    R=r.randrange
    X=range(256)
    b=list(range(8));r.shuffle(b)
    a,c,d,e,h,j,k,l=[1<<i for i in b]
    z=R(256)
    def make(fn):return bytes(fn(x^z) for x in X)
    yield 'constant',bytes([R(4)])*256
    for n in (2,3,4,5,6):
        m=sum(1<<i for i in b[:n]);f=[R(4) for _ in X]
        yield 'lut'+str(n),make(lambda x:f[x&m])
    yield 'rare4',make(lambda x:int(not x&(a|c|d|e)))
    yield 'rare6',make(lambda x:int(not x&(a|c|d|e|h|j)))
    yield 'needle',make(lambda x:int(x==0))
    u,v=R(256),R(256)
    yield 'affine',make(lambda x:((x&u).bit_count()%2)*2+(x&v).bit_count()%2)
    f=[R(4) for _ in range(9)]
    yield 'sym',make(lambda x:f[x.bit_count()])
    yield 'count',make(lambda x:min(3,(x&(255-a-c)).bit_count()))
    yield 'majority',make(lambda x:int(x.bit_count()>=4))
    yield 'bits',make(lambda x:((x&u).bit_count()>=2)+2*((x&v).bit_count()%2))
    yield 'mux',make(lambda x:(x&(a if x&h else c)>0)+2*(x&(d if x&j else e)>0))
    yield 'tree',make(lambda x: (0 if x&a else (1 if x&c else 2)) if x&d else (3 if x&e else (1 if x&h else 0)))
    yield 'list',make(lambda x:next((i%4 for i,t in enumerate(b) if x>>t&1),2))
    w=[R(4) for i in b]
    yield 'mod4',make(lambda x:sum(w[i] for i in b if x>>i&1)%4)
    w=[R(-3,4) for i in b]
    yield 'linear',make(lambda x:sum(sum(w[i] for i in b if x>>i&1)>=t for t in (-2,1,4)))
    thresholds=sorted(r.sample(range(1,256),3))
    yield 'interval',bytes(sum(x>=t for t in thresholds) for x in X)
    terms=[(1<<R(8))|(1<<R(8)) for i in range(9)]
    yield 'quad',make(lambda x:sum(x&t==t for t in terms)%2)
    yield 'runs',make(lambda x:min(3,(x&(x>>1)).bit_count()))
    yield 'period',bytes((x%7)%4 for x in X)
    yield 'noise',bytes(R(4) for x in X)

def test(t):
    seen={}; results=[];due=False
    def ask(x):
        nonlocal due
        assert not due and type(x)==int and 0<=x<256 and x not in seen
        seen[x]=t[x];due=len(seen) in (24,48,96)
        return t[x]
    def emit(table,use,note):
        nonlocal due
        assert due and len(seen)==(24,48,96)[len(results)]
        assert type(use)==bool and type(table)==bytes and len(table)==256 and max(table)<=3
        assert type(note)==str and len(note)<=180 and all(table[x]==v for x,v in seen.items())
        due=False
        results.append((int(table==t),(sum(i==j for i,j in zip(t,table))-len(seen))/(256-len(seen)),(1 if table==t else -4)*use,note))
    start=time.process_time()
    p.learn(ask,emit)
    ms=(time.process_time()-start)*1000
    assert len(results)==3 and len(seen)==96 and not due
    return results,ms
if __name__=='__main__':
    out={};base=int(sys.argv[3]) if len(sys.argv)>3 else 0
    for i in range(base,base+int(sys.argv[2])):
        for name,t in cases(i):
            if len(sys.argv)>4 and name not in sys.argv[4:]:continue
            q,ms=test(t);out.setdefault(name,[]).append((q,ms))
            if len(sys.argv)>4:print(name,[(a,round(b,2),c,n) for a,b,c,n in q])
    for name,rows in list(out.items())+[('ALL',sum(out.values(),[]))]:
        stats=[(sum(q[i][0] for q,m in rows),round(100*sum(q[i][1] for q,m in rows)/len(rows),1),sum(q[i][2] for q,m in rows),sum(q[i][2]<0 for q,m in rows)) for i in range(3)]
        print(name,len(rows),*stats,round(sum(m for q,m in rows)/len(rows),2))
    print('process CPU',round(time.process_time(),3),'rss',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
