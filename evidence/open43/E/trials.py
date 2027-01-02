"""Local deterministic development instruments and a protocol checker."""
import sys,time,tracemalloc,importlib
from random import Random
def cases(seed):
    r=Random(seed)
    def seq(n,k=4):return [r.randrange(k) for _ in range(n)]
    def par(v):return v.bit_count()&1
    def gate(x):return int(bool(x))
    U=range(256)
    for k in (0,2,3,4,5,6):
        p=r.sample(range(8),k)
        m=sum(1<<i for i in p)
        t=seq(256)
        yield 'j%d'%k,bytes(t[x&m] for x in U)
    a,b,c,d,e,f,g,h=r.sample([1<<i for i in range(8)],8)
    t=seq(256)
    yield 'tree',bytes(t[x&((b|c) if x&a else (d|e))] if not x&a else t[128+((x&(b|c))>>1)] for x in U)
    yield 'mux',bytes(gate(x&[c,d,e,f][gate(x&a)*2+gate(x&b)])+gate(x&g)*2 for x in U)
    yield 'list',bytes(next((i%4 for i,z in enumerate((a,b,c,d,e,f,g,h)) if x&z),2) for x in U)
    p,q,s,t=r.sample(range(1,256),4)
    color=r.sample(range(4),4)
    yield 'aff',bytes(color[par(x&p)+2*par(x&q)] for x in U)
    yield 'lin3',bytes(color[(par(x&p)&par(x&q))+2*par(x&s)] for x in U)
    yield 'quad',bytes(color[((par(x&p)^((a|b)&x==a|b)^((c|d)&x==c|d)))+2*(par(x&s)^(x&(e|f)==e|f))] for x in U)
    yield 'mod4',bytes((1+(x&p).bit_count()+2*(x&q).bit_count()-(x&s).bit_count())%4 for x in U)
    yield 'mod3',bytes((x%3+1)%3 for x in U)
    yield 'weight',bytes(color[x.bit_count()%4] for x in U)
    yield 'ball',bytes(int((x^p).bit_count()<=3) for x in U)
    yield 'shell',bytes(color[(x^q).bit_count()%4] for x in U)
    yield 'subsetWt',bytes(color[(x&(a|b|c|d|e|f)).bit_count()%4] for x in U)
    yield 'range',bytes(int(54<x<173)+2*(x>=215) for x in U)
    yield 'sparse',bytes(int(x&(a|b|c|d)==(p&(a|b|c|d)))+2*int(x&(e|f|g)==(s&(e|f|g))) for x in U)
    yield 'needle',bytes(int(x==p) for x in U)
    z=seq(256)
    yield 'noisy',bytes((par(x&p)^((x==s) or x==t))+2*par(x&q) for x in U)
    yield 'rand',bytes(z)
def trial(fn,t,trace=False):
    obs={};scores=[];notes=[]
    def ask(x):
        assert type(x)==int and 0<=x<256 and x not in obs and len(obs)<96
        assert len(scores)==sum(len(obs)>=n for n in (24,48,96))
        obs[x]=t[x]
        return t[x]
    def emit(tab,use,note):
        n=len(obs)
        assert n==(24,48,96)[len(scores)]
        assert type(tab)==bytes and len(tab)==256 and max(tab)<4 and type(use)==bool
        assert type(note)==str and len(note)<=180 and all(tab[x]==v for x,v in obs.items())
        e=sum(x!=y for x,y in zip(t,tab))
        scores.append((int(e==0),1-e/(256-n),(1 if not e else -4) if use else 0,int(use)))
        notes.append(('%d err=%d use=%d '%(n,e,use))+note)
    fn(ask,emit)
    assert len(obs)==96 and len(scores)==3
    return scores,notes
if __name__=='__main__':
    start=time.process_time()
    fn=importlib.import_module(sys.argv[1]).learn
    print('import_ms',round((time.process_time()-start)*1000,3))
    start=time.process_time()
    N=int(sys.argv[2]);base=int(sys.argv[3]);allres={}
    if 'mem' in sys.argv:tracemalloc.start()
    for seed in range(base,base+N):
        for name,t in cases(seed):
            scores,notes=trial(fn,t)
            allres.setdefault(name,[]).append(scores)
            if 'trace' in sys.argv:print(name,*notes,sep=' | ')
    data=sum(allres.values(),[])
    print('trials',len(data),'cpu_ms',round(1000*(time.process_time()-start)/len(data),3))
    if 'mem' in sys.argv:print('tracemalloc peak',tracemalloc.get_traced_memory())
    print('family n  [exact_count unseen_pct utility use_count] x 3')
    for name,items in [*allres.items(),('ALL',data)]:
        print(name,len(items),*(('%d %.1f %d %d'%(sum(a),sum(b)*100/len(items),sum(c),sum(d))) for a,b,c,d in (zip(*z) for z in zip(*items))),sep='  ')
