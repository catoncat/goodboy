import time,resource
t0=time.process_time()
import sys

import policy
print('policy import ms',1000*(time.process_time()-t0))
from itertools import combinations
from collections import Counter
M=[m for m in range(256) if m.bit_count()==4]
P=[m for m in range(256) if m.bit_count()==2]
R=[0,255,58,197,116,139,210,45,233,22,164,91,145,110,35,220,72,183,71,184,142,113,29,226]
def ok(m,xs,ys):
 d={}
 return all(d.setdefault(x&m,y)==y for x,y in zip(xs,ys))
def norm(b):
 d={}
 return tuple(d.setdefault(x,len(d)) for x in b)
def cases(k):
 for m in range(256):
    if m.bit_count()!=k: continue
    cells=[x for x in range(256) if x&m==x]
    for v in range(4**len(cells)):
        ys=tuple((v>>(2*i))&3 for i in range(len(cells)))
        if norm(ys)!=ys:continue
        if any(ok(m^i,cells,ys) for i in [1<<j for j in range(8)] if i&m):continue
        yield m,dict(zip(cells,ys))

import sys,time,random


import policy,initial
def judge(obs):
    fits=[]
    for s in M:
        d={}
        for x,y in obs:
            if d.setdefault(x&s,y)!=y:break
        else:
            if len(d)<16:return 0
            fits.append((s,d))
    if len(fits)==1:return 1
    if not fits:raise Exception('no consistent model')
    s,d=fits[0]
    return int(all(all(d[x&s]==f[x&m] for x in range(256)) for m,f in fits[1:]))
def play(fun,m,d):
    obs=[]
    def ask(x):
        assert type(x)==int and 0<=x<=255 and len(obs)<24 and all(q!=x for q,_ in obs)
        y=d[x&m]
        obs.append((x,y))
        return y
    t=time.process_time()
    fun(ask)
    dt=time.process_time()-t
    return judge(obs),dt,obs
def trials(n,seed):
    r=random.Random(seed)
    for k in range(3):
        for m,d in cases(k):
            yield 'low'+str(k),m,d
    for k in [3,4]:
        for kind in ['rare','two','parity','binary','four','count','mux']:
            for j in range(n):
                m=r.choice([s for s in range(256) if s.bit_count()==k])
                xs=[x for x in range(256) if x&m==x]
                r.shuffle(xs)
                flip=r.randrange(256)&m
                bits=[b for b in (1<<i for i in range(8)) if m&b]
                r.shuffle(bits)
                d={}
                for i,x in enumerate(xs):
                    z=x^flip
                    if kind=='rare':y=int(i==0)
                    if kind=='two':y=int(i<2)
                    if kind=='parity':y=z.bit_count()%2
                    if kind=='binary':y=r.randrange(2)
                    if kind=='four':y=r.randrange(4)
                    if kind=='count':y=z.bit_count()%4
                    if kind=='mux':y=int(bool(z&bits[1] if z&bits[0] else (z&bits[2]) or (k==4 and z&bits[3])))
                    d[x]=y
                yield kind+str(k),m,d

from collections import Counter
seed=829131
N=144
print('seed',seed,'sample size per random stratum',N,'low cases exhaustive modulo relabeling')
def evalset():
    for name,m,d in trials(N,seed):
        if name not in ['rare3','rare4']: yield name,m,d
    for k in [3,4]:
        for m in range(256):
            if m.bit_count()!=k:continue
            cells=[x for x in range(256) if x&m==x]
            for v in cells:
                yield 'rare'+str(k),m,{x:int(x==v) for x in cells}
stats={}
with open('trials.tsv','w') as log:
    print('family','mask','labels_ascending_submasks','initial_unique','policy_unique','cpu_us','probes_hex','readings',sep='\t',file=log)
    for name,m,d in evalset():
        a=play(initial.probe,m,d)[0]
        b,dt,obs=play(policy.probe,m,d)
        v=stats.setdefault(name,[0,0,0,0,0])
        v[0]+=1;v[1]+=a;v[2]+=b;v[3]+=dt;v[4]=max(v[4],dt)
        print(name,m,''.join(str(d[x]) for x in sorted(d)),a,b,round(dt*1e6),''.join('%02x'%x for x,y in obs),''.join(str(y) for x,y in obs),sep='\t',file=log)
print('family n initial policy mean_ms max_ms')
for name,(n,a,b,dt,mx) in stats.items():print(name,n,a,b,round(1000*dt/n,3),round(1000*mx,3))
n,a,b,dt,_=map(sum,zip(*stats.values()))
print('total',n,a,b,round(1000*dt/n,3))
print('process cpu s',time.process_time(),'maxrss bytes',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
