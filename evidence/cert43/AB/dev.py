import sys,time,random,itertools
sys.path[:0]=['outputs']
import initial
from itertools import combinations
Ms=[[sum(1<<i for i in c) for c in combinations(range(8),d)] for d in range(5)]
subs={m:[x for x in range(256) if x&m==x] for group in Ms for m in group}
def judge(xs,ys):
    f=None
    count=0
    for m in Ms[4]:
        a={}
        for x,y in zip(xs,ys):
            k=x&m
            if a.setdefault(k,y)!=y:break
        else:
            if len(a)!=16:return 0
            count+=1
            if f is None:f=[a[i&m] for i in range(256)]
            elif any(a[i&m]!=f[i] for i in range(256)):return 0
    return int(count>0)
def cases(n,seed):
    r=random.Random(seed)
    for kind,d in [('const',0),('one',1),('two',2),('three',3),('tr_s',3),('tr_x',3),('four',4),('bool',4),('rare1',4),('rare2',4),('rare3',4),('xor',4),('major',4),('mux',4),('skew',4)]:
        for j in range(n if d else 1):
            m=r.choice(Ms[d]);ks=subs[m];l=len(ks)
            p=r.randrange(l)
            if kind[:4]=='rare' or kind=='tr_s':
                indexes=r.sample(range(l),1 if d==3 else int(kind[-1]))
                a=[int(i in indexes) for i in range(l)]
            elif kind in ('xor','tr_x','one'):a=[i.bit_count()%2 for i in range(l)]
            elif kind=='major':a=[int((i^p).bit_count()>=3) for i in range(l)]
            elif kind=='mux':
                a=[int(bool(i&2)) if i&1 else int(bool(i&4))^int(bool(i&8)) for i in range(l)]
            elif kind=='skew':a=[r.choice((0,0,0,0,0,1,2,3)) for i in range(l)]
            else:a=[r.randrange(2 if kind=='bool' else 4) for _ in range(l)]
            t=dict(zip(ks,a));yield kind,[t[x&m] for x in range(256)]
def run(pol,n,seed):
    start=time.process_time();res={}
    for kind,f in cases(n,seed):
        xs=[];ys=[]
        def ask(x):
            assert type(x) is int and 0<=x<=255 and x not in xs and len(xs)<24
            xs.append(x);y=f[x];ys.append(y);return y
        st=time.process_time()
        pol.probe(ask)
        dt=time.process_time()-st
        ok=judge(xs,ys)
        r=res.setdefault(kind,[0,0,0,0])
        r[0]+=ok;r[1]+=1;r[2]+=dt;r[3]+=len(xs)
    print(pol.__name__,'seed',seed,'n',n,'cpu',round(time.process_time()-start,3))
    for k,(a,b,t,q) in res.items():print('%-7s %4d/%-4d %6.3fms %.2fq'%(k,a,b,1e3*t/b,q/b))
if __name__=='__main__':
    print(initial.ROWS)
    print('coverage',min(len({x&m for x in initial.ROWS}) for m in Ms[4]))
    for name in sys.argv[3:]:run(__import__(name),int(sys.argv[1]),int(sys.argv[2]))
