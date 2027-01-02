from time import perf_counter,process_time
start=perf_counter()
import policy
print("wall import ms",1000*(perf_counter()-start))
from random import Random
import resource
rng=Random(1347)
def probe(t):
    query=[];out=[]
    def ask(x):
        assert type(x)==int and 0<=x<256 and x not in query
        assert len(out)==sum(len(query)>=n for n in (24,48,96))
        query.append(x)
        return t[x]
    def emit(tab,use,note):
        assert type(tab)==bytes and len(tab)==256 and max(tab)<=3
        assert type(use)==bool and type(note)==str and len(note)<=180
        assert len(query)==(24,48,96)[len(out)] and all(tab[x]==t[x] for x in query)
        out.append((tab,use,note))
    policy.learn(ask,emit)
    assert len(query)==96 and len(out)==3
    return query,out
suite=[bytes(rng.choices(range(4),weights=[40,k,k,k],k=256)) for k in (1,2,5,10,40) for _ in range(4)]
suite+= [bytes([j]*256) for j in range(4)]
start=process_time()
a=[probe(t) for t in suite]
assert a==[probe(t) for t in reversed(suite)][::-1]
print("48 calls across reordered cases, protocol and deterministic replay PASS")
print("mean CPU ms",1000*(process_time()-start)/48,"RSS bytes",resource.getrusage(0).ru_maxrss)
