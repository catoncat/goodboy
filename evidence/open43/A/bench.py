import sys, time, resource, gc
from random import Random
start=time.process_time()
mod=__import__(sys.argv[1])
imp=time.process_time()-start
R=range(256)
def cases(seed,num):
    r=Random(seed)
    ri=r.randrange
    def wire(k):return sum(1<<j for j in r.sample(range(8),k))
    def tab(n):return [ri(4) for i in range(n)]
    for i in range(num):
        a,b,c,d,e=[ri(1,256) for _ in range(5)]
        bits=r.sample([1<<j for j in range(8)],8)
        u,v,w,t,h,j,k,l=bits
        g=tab(256)
        p=lambda x:(x.bit_count()&1)
        f=lambda x:x.bit_count()
        for size in (2,3,4,5,6):
            m=wire(size)
            yield "proj"+str(size),bytes(g[x&m] for x in R)
        yield "par",bytes(p(a&x)+2*p(b&x) for x in R)
        yield "quot",bytes(g[p(a&x)+2*p(b&x)+4*p(c&x)] for x in R)
        yield "count",bytes(g[f(x^a)] for x in R)
        m=wire(5)
        yield "subcount",bytes(g[f((x^a)&m)] for x in R)
        yield "linear",bytes((f(a&x)-f(b&x)+2*f(c&x)+d)%4 for x in R)
        yield "mux",bytes(g[(x&(v|w|t)) if x&u else (x&(h|j|k))] for x in R)
        yield "rules",bytes(3 if x&u and not x&v else 1 if x&w and x&t else 2 if x&h or x&j else 0 for x in R)
        yield "mix",bytes(p(a&x) if x&u else 2+p(b&x) for x in R)
        yield "quad",bytes(p(a&x)*p(b&x)+2*(p(c&x)^p(d&x)*p(e&x)) for x in R)
        yield "period",bytes(g[x%(5+i*2%14)] for x in R)
        yield "steps",bytes((x>=a)+(x>=b)+(x>=c) for x in R)
        yield "rare",bytes(3 if (x&m)==(a&m) else 0 for x in R)
        yield "needle",bytes(int(x==a) for x in R)
        yield "const",bytes([a%4]*256)
        yield "noise",bytes(g)
        weights=[ri(9)-4 for _ in range(8)]
        yield "threshold",bytes(int(sum(q*(1 if x>>j&1 else -1) for j,q in enumerate(weights))>=0) for x in R)
        yield "two",bytes(int((x^a)&(u|v|w)==0)+2*int(f((x^b)&(t|h|j))>=2) for x in R)
def run(truth):
    seen={}; results=[]
    def ask(x):
        assert type(x)==int and x in R and x not in seen
        assert len(results)==sum(len(seen)>=n for n in (24,48,96))
        seen[x]=truth[x]
        return truth[x]
    def emit(table,use,note):
        n=len(seen)
        assert n==(24,48,96)[len(results)]
        assert type(table)==bytes and len(table)==256 and max(table)<4
        assert type(use)==bool and type(note)==str and len(note)<=180
        assert all(table[x]==y for x,y in seen.items())
        errors=sum(a!=b for a,b in zip(table,truth))
        results.append((int(errors==0),1-errors/(256-n),int(use),int(use and errors>0),note))
    st=time.process_time()
    mod.learn(ask,emit)
    elapsed=time.process_time()-st
    assert len(seen)==96 and len(results)==3
    return elapsed,results
allres={}; times=[]
for name,truth in cases(int(sys.argv[2]),int(sys.argv[3])):
    dt,rows=run(truth)
    allres.setdefault(name,[]).append(rows); times.append(dt)
    if len(sys.argv)>4: print("TRACE",name,round(dt*1000,2),rows)
def stats(data):
    s=[]
    for part in zip(*data):
        exact,unseen,adopt,bad=[sum(col) for col in list(zip(*part))[:4]]
        s.append("%3d %5.1f %3d/%2d %+4d"%(exact,100*unseen/len(data),adopt,bad,adopt-5*bad))
    return " | ".join(s)
print("family       exact unseen% use/bad score   @24 | @48 | @96")
for name,data in allres.items(): print("%-12s"%name,stats(data))
print("ALL",len(times),stats(sum(allres.values(),[])))
print("import ms %.2f mean ms %.3f max %.3f RSS raw %d CPU %.3f"%(imp*1000,1000*sum(times)/len(times),max(times)*1000,resource.getrusage(0).ru_maxrss,time.process_time()-start))
