"""Finite experiments. Every state depending on readings lives inside learn."""
from itertools import combinations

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
    for k in range(1,8):
        for f in (lambda x: W[x^(x>>k)],lambda x:W[x&((x>>k)|(x<<(8-k))&255)],lambda x:abs((x>>k)-(x&((1<<k)-1))),lambda x: W[(x>>k)]-W[x&((1<<k)-1)]+8,lambda x: W[x>>k]+2*W[x&((1<<k)-1)],lambda x: x>>((x>>k)&7)&1):
            a=bytes(map(f,D))
            lib.append((a,len(set(a)),10,'重编码%d'%k))
    split=len(lib)
    for m in range(1,256):
        if W[m]<2:continue
        z=m
        while z:
            if z*2>m:
                key=bytes(W[(i^z)&m] for i in D)
                lib.append((key,W[m]+1,7+(m!=255)*3+(z!=m)*3,'带符号计数%02x/%02x'%(m,z)))
            z=(z-1)&m
    # Transpose the 3272 count maps. Four bit planes let one pair
    # refute thousands of maps with four machine-level big-int XORs.
    simp=lib[:split]
    maps=lib[split:]
    masks=[]
    for x in D:
        planes=[bytearray((len(maps)+7)//8) for _ in range(4)]
        for i,(key,size,prior,name) in enumerate(maps):
            k=key[x]; b=1<<(i%8); j=i//8
            if k&1:planes[0][j]|=b
            if k&2:planes[1][j]|=b
            if k&4:planes[2][j]|=b
            if k&8:planes[3][j]|=b
        masks.append(tuple(int.from_bytes(a,'little') for a in planes))
    return simp,maps,masks
LIB,COUNTS,PLANES=_library()

def _maps(order,obs):
    yield from LIB
    live=(1<<len(COUNTS))-1
    for j,x in enumerate(order):
        a,b,c,d=PLANES[x]
        for y in order[:j]:
            if obs[x]==obs[y]:continue
            e,f,g,h=PLANES[y]
            live&=(a^e)|(b^f)|(c^g)|(d^h)
            if not live:return
        if live.bit_count()<24:break
    while live:
        b=live&-live
        yield COUNTS[b.bit_length()-1]
        live^=b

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
def _quot(order,obs,add):
    # A period hypothesis is a vector space. A single unequal pair
    # vetoes every space containing that difference.
    cnt=[0]*256
    for j,x in enumerate(order):
        a=obs[x]
        for y in order[:j]:
            d=x^y
            if a!=obs[y]:cnt[d]=-1000
            else:cnt[d]+=1
    good=[d for d in range(1,256) if cnt[d]>=0]
    if len(good)<3 or len(good)>184:return
    good.sort(key=lambda d:-(cnt[d]*2+(W[d]==1)))
    tested=set()
    for seed in good[:5]:
        space=[0,seed]
        for d in good:
            if d in space:continue
            if all(cnt[d^e]>=0 for e in space):space.extend([d^e for e in space])
        k=256//len(space)
        if k>min(64,len(order)) or frozenset(space) in tested:continue
        tested.add(frozenset(space))
        t=[4]*256
        for x in order:
            if t[x]==4:
                for e in space:t[x^e]=obs[x]
        todo=[]
        for x in ORDER:
            if t[x]==4:
                todo.append(x)
                for e in space:t[x^e]=0
        add(12+k*1.55+len(todo),bytes(t),'平移不变群%d'%len(space),todo,not todo and k*2<=len(order))

def _tree(known,y):
    # Minimum leaves over all discriminating splits, with memoized
    # training subsets. A leaf's extension depends on its path.
    memo={}
    def solve(s):
        if s in memo:return memo[s]
        if len(memo)>1800:return 200,0
        z=y&s
        if not z:return (1,0)
        if z==s:return (1,U)
        best=1000;pred=0
        for k in X:
            a=s&k
            if not a or a==s:continue
            b=s^a
            l,p=solve(a)
            if l>=best-1:continue
            r,q=solve(b)
            if l+r<best:
                best=l+r;pred=(p&k)|(q&~k)
                if best==2:break
        memo[s]=(best,pred)
        return memo[s]
    ans=solve(known)
    memo.clear()
    return ans

def _sparse(known,y,basis=MON):
    # Meet in the middle, shortest parity of up to four monomials.
    if not y:return 0,0
    bank={0:0}
    for v in basis:
        bank.setdefault(v&known,v)
    if y in bank:return bank[y],1
    for i,a in enumerate(basis):
        for b in basis[:i]:
            t=a^b
            bank.setdefault(t&known,t)
    if y in bank:return bank[y],2
    for i,a in enumerate(bank):
        if a^y in bank:return bank[a]^bank[a^y],3 if i<=len(basis) else 4
    return None,0

def _box(order,obs,add):
    labels=set(obs)-{4}
    if len(labels)!=2:return
    for v in labels:
        pts=[x for x in order if obs[x]==v]
        if len(pts)>len(order)//2:continue
        mask=255;origin=pts[0]
        for x in pts:mask&=~(x^origin)
        if any(not (x^origin)&mask and obs[x]!=v for x in order):continue
        other=next(y for y in labels if y!=v)
        todo=[]
        for b in B:
            if mask&b and not any((x^origin)&mask==b for x in order):todo.append(origin^b)
        t=bytes(other if (x^origin)&mask else v for x in D)
        add(5+2*W[mask]+len(todo),t,'单色子立方%02x'%mask,todo,not todo and len(pts)>=2)

def _features():
    # Classes compiled as bit masks, usable even when the instrument
    # combines two unrelated mechanisms in an unknown output basis.
    bank=[]
    for key,k,prior,name in LIB+COUNTS:
        if k>19:continue
        groups={}
        for x,val in enumerate(key):groups[val]=groups.get(val,0)|(1<<x)
        groups=tuple(sorted(groups.values(),key=int.bit_count,reverse=True))
        bank.append((prior*.66+k,groups,name))
    bank.sort(key=lambda p:p[0])
    return bank
FEATURES=_features()
PAR=[0]
for col in X: PAR+=[k^col for k in PAR]
HIGH=MON+[a&b&c for a,b,c in combinations(X,3)]

def _factor(known,y,n):
    best=100
    result=None
    no=known^y
    for cost,groups,name in FEATURES:
        if cost>=best:break
        t=miss=0
        for g in groups:
            if y&g:
                if no&g:break
                t|=g
            elif not no&g:
                miss+=1
                if y.bit_count()>n//2:t|=g
        else:
            if cost+miss*1.6<best:
                best=cost+miss*1.6
                todo=tuple((g&-g).bit_length()-1 for g in groups if not known&g)
                result=(best,t,not miss and n>=40,name,todo)
    return result

def _repair(known,y,n):
    for t in PAR:
        e=(t&known)^y
        w=e.bit_count()
        if w>n//2:t^=U;e^=known;w=n-w
        if w<=2 and w*12<=n:
            return (10+7*w,t^e,False,'一次修补')
    return None

def _binary(known,ys,n,add,strong):
    parts=[]
    for j,y in enumerate(ys):
        if y in ys[:j]:
            parts.append(parts[ys.index(y)])
            continue
        opts=[]
        t,r=_poly(known,y)
        if t!=None:
            a=t
            for k,b in zip(X,B):a^=(a<<b)&k
            affine=not a&~AFF
            z=a.bit_count()
            if affine:opts.append((min(10,1+z*2),t,True,'一次'))
            elif r==37:opts.append((min(38,4+z*4),t,True,'二次'))
            elif n>=21:
                s,w=_sparse(known,y)
                if s is not None:opts.append((4*w+2,s,w<=2,'稀疏'))
        if not strong and (not opts or opts[0][0]>10):
            if n>=24:
                q=_factor(known,y,n)
                if q:opts.append(q)
                q=_repair(known,y,n)
                if q:opts.append(q)
            if n>=48 and n!=68 and not opts and (j<2 or parts[0][0]>30):
                t,w=_sparse(known,y,HIGH)
                if t is not None:opts.append((w*6+3,t,n>=48,'稀疏三次'))
        if not strong and (not opts or min(opts)[0]>19) and (j<2 or parts[0][0]>=30 or parts[1][0]>=30) and n!=68 and not (n==96 and j==2 and all(p[0]>65 for p in parts)):
            l,p=_tree(known,y)
            if l<100:opts.append((4.1*l-1,p,n>=max(48,10*l),'树%d'%l))
        p=min(opts) if opts else (999,None,False,'')
        parts.append(p if len(p)==5 else (*p,()))
    for i,j in ((0,1),(0,2),(1,2)):
        c,a,v,f,h=parts[i];d,b,w,g,l=parts[j]
        if a is None or b is None:continue
        if i==1:a,b=a^b,a
        elif j==2:b^=a
        add(c+d+1,_bytes(a,b<<1),f+'⊕'+g,h+l,v and w and (n>=48 or c+d<=20))
AFF=sum(1<<i for i in [0]+B)
def _bytes(a,b):
    return bytes(((a>>i)&1)|((b>>i)&2) for i in D)
def _fit(order,obs,known,ys):
    n=len(order)
    # Exact quotient tests. Reserve four as "unseen".
    cand=[]
    def add(cost,t,desc,todo=(),ok=True):
        cand.append((cost,t,desc,todo,ok))
    if all(obs[i]==obs[order[0]] for i in order):
        return [(1,bytes([obs[order[0]]])*256,'常值',(),True)]
    for key,size,prior,name in _maps(order,obs):
        if size>n*1.8:continue
        vals=[4]*256 if name.startswith('投') else [4]*size if name.startswith(('周','带')) else [4]*256
        for i in order:
            k=key[i];y=obs[i]
            if vals[k]==4:vals[k]=y
            elif vals[k]!=y:break
        else:
            used=len(vals)-vals.count(4)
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
                        j=min((j for j,y in enumerate(vals) if y<4),key=lambda j:abs(k-j))
                        vals[k]=vals[j]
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
    _box(order,obs,add)
    strong=min(p[0] for p in cand)<=min(25,n*.74)
    if not strong and n>=24:_quot(order,obs,add)
    _binary(known,ys,n,add,strong)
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
        if n not in (16,24,36,48,68,96):continue
        pool=_fit(order,obs,known,(a,b,a^b))
        if last is not None:
            err=[x for x in order if last[x]!=obs[x]]
            if not err and oldcost<pool[0][0] and not oldholes:
                pool.insert(0,(oldcost,last,oldname,(),oldok))
            if len(err)<=2 and err and oldcost+9*len(err)<pool[0][0]:
                patch=bytearray(last)
                for x in err:patch[x]=obs[x]
                pool.insert(0,(oldcost+9*len(err),bytes(patch),oldname+'加例外',(),False))
        oldcost,_,oldname,oldholes,oldok=pool[0]
        cost,t,name,missing,ok=pool[0]
        others=[p for p in pool[1:] if p[1]!=t and p[0]<=cost+5]
        errors=sum(last[i]!=obs[i] for i in order) if last else 0
        if n in (24,48,96):
            labels=len(set(obs))-1
            use=ok and not others and cost<n*1.48 and labels>=2
            if n==24:
                use=use and labels>=3 and cost<=27 and errors==0 and not (name=='一次⊕一次' and cost<12)
            if n==48:
                use=use and (errors==0 or labels>=3 and cost<=35 and '树' not in name)
            if n<96 and labels>=3 and min(obs.count(v) for v in set(obs)-{4})<2:
                use=False
            # A cheap one-bit law and a law with one unseen exception
            # are nearly indistinguishable. Keep it provisional.
            if labels==2 and name=='一次⊕一次':
                use=False
            if n==96 and ok and not others and labels>=3 and errors==0 and cost<=100:use=True
            if n==24 and (name.startswith('投影') and cost<13 or '分段' in name):use=False
            emit(t,bool(use),f'{name}，待探{len(missing)}处，上轮外推错{errors}点，近分异表{len(others)}张。新反例触发重选或加例外，未排除漏测。')
        last=t
        if n==96:break
        todo=list(missing)
        for _,u,_,holes,_ in others[:3]:
            todo.extend([x for x in ORDER if u[x]!=t[x]][:2])
        if name.startswith('分段') and '例外' not in name:
            period=int(name[4:])
            for j in (0,period-1):
                if obs[j]==4:todo.append(j)
        if n>=24 and not missing and not others and not name.startswith('分段'):
            for x in (0,255,85,170,15,240,1,128):
                if obs[x]==4:todo.append(x)
        if n==16 and not todo:
            # Test a discarded variable directly rather than relying on
            # incidental collisions in the remaining random probes.
            if name.startswith('投影'):
                mask=int(name[2:4],16)
                todo.extend(order[j]^b for j,b in enumerate(B) if not b&mask)
            else:
                todo.extend((0,255,85,170))
        if name.startswith('单色') and '例外' not in name:
            origin=min(order,key=lambda x:obs.count(obs[x]))
            todo.extend(origin^b for b in B)
        if name.startswith('分段') and '例外' not in name and missing:
            # Probe the remaining gaps in parallel until they close.
            for pos in missing:
                k=pos%period
                left=max(x%period for x in order if x%period<k)
                right=min(x%period for x in order if x%period>k)
                for step in (1,-1,2,-2,3,-3):
                    if left<k+step<right:todo.append(k+step)
        plan=todo[::-1]
