"""Finite experiments. Every state depending on readings lives inside learn."""
from itertools import combinations
from functools import lru_cache
D=range(256)
U=(1<<256)-1
B=[1<<i for i in range(8)]
W=bytes(i.bit_count() for i in D)
X=[sum(1<<x for x in D if x&b) for b in B]
MON=[U]+X+[a&b for a,b in combinations(X,2)]
def _order():
    # Fixed scrambled permutation.
    s=24357
    a=list(D)
    for i in range(255,0,-1):
        s=(1664525*s+1013904223)&0xffffffff
        j=(s>>8)%(i+1)
        a[i],a[j]=a[j],a[i]
    return tuple(a)
ORDER=_order()
def _library():
    lib=[]
    for m in sorted(D,key=W.__getitem__):
        k=W[m]
        lib.append((bytes(i&m for i in D),1<<k,2+2*k,'投影%02x'%m))
    for k in range(3,66):
        lib.append((bytes(i%k for i in D),k,6+k//12,'周期%d'%k))
    for k in range(1,8):
        for f in (lambda x:W[x&(x>>k)],lambda x:W[(x^(x>>k))&((1<<(8-k))-1)],lambda x:W[x|(x>>k)],lambda x:(x>>k)-(x&((1<<k)-1))+128,lambda x:(x>>k)+(x&((1<<k)-1)),lambda x: (x>>k)^(x&((1<<k)-1)),lambda x:int((x>>k)>(x&((1<<k)-1)))+int((x>>k)>=(x&((1<<k)-1)))):
            a=bytes(map(f,D))
            lib.append((a,len(set(a)),8,'移位组合%d'%k))
    for m in range(1,256):
        if W[m]<2:continue
        z=m
        while z:
            if z*2>m:
                key=bytes(W[(i^z)&m] for i in D)
                lib.append((key,W[m]+1,7+(m!=255)*3+(z!=m)*3,'带符号计数%02x/%02x'%(m,z)))
            z=(z-1)&m
    return lib
LIB=_library()
def _poly(known,y):
    base={}
    for col in MON:
        v=col&known
        while v:
            b=v&-v
            if b not in base:
                base[b]=(v,col)
                break
            a,d=base[b]
            v^=a;col^=d
    z=y
    t=0
    while z:
        p=base.get(z&-z)
        if p is None: return None,len(base)
        z^=p[0];t^=p[1]
    return t,len(base)
def _anf(t):
    a=t
    for k,b in zip(X,B):a^=(a<<b)&k
    return a.bit_count()
def _bytes(a,b):
    return bytes(((a>>i)&1)|((b>>i)&2) for i in D)
def _fit(order,obs,known,ys,stage):
    n=len(order)
    # Exact quotient tests. Reserve four as "unseen".
    cand=[]
    def add(cost,t,desc,todo=(),ok=True):
        cand.append((cost,t,desc,todo,ok))
    for key,size,prior,name in LIB:
        if size>n*1.6:continue
        vals=[4]*256 if name.startswith('投') else [4]*size if name.startswith(('周','带')) else [4]*256
        for i in order:
            k=key[i];y=obs[i]
            if vals[k]==4:vals[k]=y
            elif vals[k]!=y:break
        else:
            used=4-len(set(vals)) if False else len(vals)-vals.count(4)
            cost=prior+size*1.4+0.4*(size-used)
            cand.append((cost,key,name,(vals,size-used),True))
    cand.sort(key=lambda a:a[0])
    raw,cand=cand[:6],[]
    common=max(range(4),key=lambda v:obs.count(v))
    for cost,key,name,(vals,miss),ok in raw:
        todo=[]
        if miss:
            for i in ORDER:
                k=key[i]
                if vals[k]==4:
                    todo.append(i)
                    if name.startswith('带'):
                        vals[k]=min((j for j,y in enumerate(vals) if y<4),key=lambda j:abs(k-j))
                        vals[k]=vals[vals[k]]
                    elif name.startswith('投'):
                        j=min(order,key=lambda j:W[key[j]^k])
                        vals[k]=obs[j]
                    else: vals[k]=common
        add(cost,bytes(vals[v] for v in key),name,todo,not miss)
    # Piecewise constant in integer order, optionally periodic.
    for period in (256,128,64,32,16):
        m={}
        for i in order:
            k=i%period
            if k in m and m[k]!=obs[i]:break
            m[k]=obs[i]
        else:
            s=sorted(m)
            t=bytearray([m[s[0]]])*period
            todo=[];changes=0;lo=0
            for a,b in zip(s,s[1:]):
                if m[a]!=m[b]:
                    changes+=1
                    mid=(a+b+1)//2
                    t[lo:mid]=bytes([m[a]])*(mid-lo)
                    lo=mid
                    if b-a>1:todo.append(((a+b)//2)+period*(order[0]//period))
            t[lo:]=bytes([m[s[-1]]])*(period-lo)
            add(7+changes*6+len(todo)+int(period!=256)*2,bytes(t)*(256//period),'分段周期%d'%period,todo,not todo and changes<=6)
    # Two output coordinates can obey different equations.
    parts=[]
    for y in ys:
        t,r=_poly(known,y)
        if t is None: parts.append((999,None,False));continue
        z=_anf(t)
        affine=all((t&k)==0 or True for k in ())
        a=t
        for k,b in zip(X,B):a^=(a<<b)&k
        affine=not a&~sum(1<<i for i in [0]+B)
        parts.append((min(10,2+z*2) if affine else min(38,6+z*4),t,affine or r==37))
    for i,j in ((0,1),(0,2),(1,2)):
        c,a,v=parts[i];d,b,w=parts[j]
        if a is None or b is None: continue
        if i==1:a,b=a^b,a
        elif j==2:b^=a
        add(c+d+1,_bytes(a,b<<1),'异或多项式',(),v and w and (n>=48 or c+d<=20))
    cand.sort(key=lambda a:a[0])
    return cand
def learn(ask,emit):
    obs=[4]*256;known=0;order=[];a=b=0
    plan=[]
    last=None
    for n in range(1,97):
        while plan and obs[plan[-1]]!=4:plan.pop()
        i=plan.pop() if plan else next(i for i in ORDER if obs[i]==4)
        y=ask(i);order.append(i);obs[i]=y
        known|=1<<i
        if y&1:a|=1<<i
        if y&2:b|=1<<i
        if n not in (16,24,48,96):continue
        pool=_fit(order,obs,known,(a,b,a^b),n)
        cost,t,name,missing,ok=pool[0]
        others=[p for p in pool[1:] if p[1]!=t and p[0]<=cost+5]
        errors=sum(last[i]!=obs[i] for i in order) if last else 0
        if n!=16:
            use=ok and not others and cost<n*1.5 and (name!='投影00' or n>=48)
            emit(t,bool(use),f'{name}，缺{len(missing)}组；上轮外推错{errors}点，近似等价竞争表{len(others)}张。新冲突淘汰当前解释。')
        last=t
        if n==96:break
        todo=list(missing)
        for _,u,_,holes,_ in others[:3]:
            todo.extend([x for x in ORDER if u[x]!=t[x]][:2])
        plan=todo[::-1]
