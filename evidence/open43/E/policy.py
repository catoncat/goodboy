"""Finite, deterministic falsification on an eight dimensional cube."""
from math import log2

U=range(256)
F=(1<<256)-1
B=[1<<i for i in U]
S=B[:8]
def bits(z):
    while z:
        a=z&-z
        yield a.bit_length()-1
        z-=a

def truth(f):
    return sum(B[x] for x in U if f(x))
D=[truth(lambda x:x&i) for i in S]
P=[truth(lambda x:(x&i).bit_count()&1) for i in U]
Q=[a&b for j,a in enumerate(D) for b in D[:j]]
COL=[F]+D+Q
ROWS=[sum(1<<i for i,c in enumerate(COL) if c&B[x]) for x in U]
# Perturbations invisible to a particular subset of switches.
ORDER=sorted(U,key=int.bit_count)
SUB=[truth(lambda x:not (x&m)) for m in U]
COST=[0,3,4.8,5.8,6.1,5.8,4.8,3,0]
def groups(f):
    out={}
    for x in U:
        k=f(x)
        out[k]=out.get(k,0)|B[x]
    return tuple(out[x] for x in sorted(out))
SHAPES=([('总重',1,groups(int.bit_count))]+
        [('距离%02x'%m,8,groups(lambda x:(x^m).bit_count())) for m in range(1,128)]+
        [('计数%02x'%m,COST[m.bit_count()]+1,groups(lambda x:(x&m).bit_count())) for m in ORDER if 2<=m.bit_count()<8]+
        [('周期%d'%k,2+log2(k),groups(lambda x:x%k)) for k in range(3,18) if k&(k-1)])
def perm():
    a=list(U)
    v=317
    for i in range(255,0,-1):
        v=(1664525*v+1013904223)&0xffffffff
        j=(v*(i+1))>>32
        a[i],a[j]=a[j],a[i]
    return a
ORDERX=perm()
def start():
    # A small dispersed design. Avoid a purely linear code (parity aliases).
    picked=[0,255]
    span={0,255}
    for _ in range(12):
        def gain(x):
            return sum((0,1,6,19,49,115,250,500,10000)[8-(x^y).bit_count()] for y in picked)
        pool=[x for x in ORDERX if x not in span] if len(span)<256 else ORDERX
        a=min(pool,key=gain)
        picked.append(a)
        span.update([i^a for i in span])
    return picked
START=start()

def expand(z,m):
    for i,d in zip(S,D):
        if not m&i:
            z |= ((z&d)>>i)|((z&(F^d))<<i)
    return z

def projections(diff,extra=0):
    out=[]
    limit=6
    for m in ORDER:
        k=m.bit_count()
        if k>limit:break
        if not SUB[m]&diff:
            if not out:limit=min(6,k+extra)
            if not any(m&i==i for i in out):out.append(m)
    return out

def tree(pos,neg):
    # Try two different first cuts at shallow nodes, compare actual subtree lengths.
    probes=0
    def rec(p,n,area,depth):
        nonlocal probes
        if not p or not n:
            if (p|n).bit_count()<3:probes|=area
            return 0,area if p else 0
        pc=p.bit_count()
        nc=n.bit_count()
        opts=[]
        for d in D:
            a=(p&d).bit_count()
            b=(n&d).bit_count()
            if not (0<a+b<pc+nc):continue
            if (a==pc and not b) or (b==nc and not a):
                return 1,area&(d if a else ~d)
            loss=a*b/(a+b)+(pc-a)*(nc-b)/(pc+nc-a-b)
            opts.append((loss,d))
        opts.sort()
        best=100
        for _,d in opts[:2 if depth<2 else 1]:
            l,x=rec(p&d,n&d,area&d,depth+1)
            if l>=best:continue
            r,y=rec(p&~d,n&~d,area&~d,depth+1)
            if l+r+1<best:
                best,z=l+r+1,x|y
            if best<=2:break
        return best,z
    size,z=rec(pos,neg,F,0)
    return size,z,probes

def gf(seen):
    # At each pivot keep both the reduced row and the input equations used.
    piv={}
    for x in seen:
        a=ROWS[x]
        v=B[x]
        while a:
            j=(a&-a).bit_length()-1
            if j not in piv:
                piv[j]=(a,v)
                break
            u,w=piv[j]
            a^=u
            v^=w
    return sorted(piv.items(),reverse=True)

def fitgf(piv,p,obs):
    z=coef=0
    for j,(a,v) in piv:
        if ((v&p).bit_count()^(a&coef).bit_count())&1:
            coef|=1<<j
            z^=COL[j]
    if z&obs!=p:return None
    k=(coef>>9).bit_count()
    return (9 if not k else min(37,10+k*log2(77/k))),z,k

def runs(p,obs):
    seq=list(bits(obs))
    val=bool(p&B[seq[0]])
    z=F if val else 0
    last=seq[0]
    probe=cnt=0
    for i in seq[1:]:
        if bool(p&B[i])!=val:
            val=not val
            cnt+=1
            z^=F<<(1+(last+i)//2)&F
            if i>last+1:
                for j in (1,2,3):probe|=B[(last*(4-j)+i*j)//4]
        last=i
    return cnt,z,probe

def arm(p,obs,piv,ms,affine,corrections):
    n=obs.bit_count()
    neg=obs^p
    nt,base,todo=tree(p,neg)
    # score, table, untested blocks, description, complete, structure size
    h=[(1+4.0*nt,base,todo,'树%d'%nt,True,nt)]
    def add(c,z,u,tag,ok=True,size=1):
        h.append((c,z,u,tag,ok,size))
    for m in ms[:10]:
        k=m.bit_count()
        known=expand(obs,m)
        missing=F^known
        cells=known.bit_count()>>(8-k)
        z=expand(p,m)|(missing&base)
        add(COST[k]+cells+.46*((1<<k)-cells),z,missing,'开关%02x'%m,not missing,k)
    if piv:
        g=fitgf(piv,p,obs)
        if g:
            cost,z,k=g
            add(cost,z,0,'异或%d'%k,len(piv)==37 or not k,k+1)
    # Factoring off a parity reduces a search over formulas to exact set lookup.
    if p in affine:
        add(9,affine[p],0,'奇偶')
    else:
        if n<=48:
            for a,cost,label in corrections:
                b=affine.get(p^(a&obs))
                if b is not None:
                    add(cost,a^b,0,label,n>=24)
                    break
        besterr=4
        for masked,a in affine.items():
            err=(p^masked).bit_count()
            if err<besterr:
                besterr=err
                za=a
        if besterr<=min(3,n//12):
            add(9+besterr*log2(n), (za&~obs)|p,0,'奇偶带例外',False)
    # A rare outcome may live on a translated subspace rather than a subcube.
    for rare,other,flip in ((p,neg,0),(neg,p,F)):
        if rare.bit_count()<4:continue
        carrier=F
        codim=0
        for masked,a in affine.items():
            if masked&rare==rare and carrier&~a:
                carrier&=a
                codim+=1
        if not carrier&other and codim>1:
            add(2+codim*(9-codim),carrier^flip,0,'仿射子空间%d'%codim,rare.bit_count()>=11-codim)
    # The smallest subcube containing all positives. Challenge every fixed literal.
    for rare,other,flip in ((p,neg,0),(neg,p,F)):
        cube=F
        fixed=[]
        for i,d in zip(S,D):
            if not d&rare or not (~d)&rare:
                fixed.append(i)
                cube&=d if d&rare else F^d
        if cube&other:continue
        risk=0
        for i in fixed:
            neighbour=(cube>>i) if cube&D[i.bit_length()-1] else cube<<i
            if not neighbour&other:risk|=neighbour
        k=len(fixed)
        add(2+COST[k]+k,cube^flip,risk,'合取%d'%k,not risk and rare.bit_count()>=3,k)
    cnt,z,u=runs(p,obs)
    if cnt<=6:add(3+cnt*6,z,u,'区间%d'%cnt,not u,cnt)
    for tag,c,gs in SHAPES:
        z=u=0
        for g in gs:
            if g&p:
                if g&neg:break
                z|=g
            elif not g&neg:u|=g
        else:
            # Prefer a short periodic continuation or constant end segments.
            if u:
                vals=[1 if g&p else 0 if g&neg else None for g in gs]
                for step in range(2,min(5,len(gs)//2+1)):
                    if all(len(set(vals[j::step])-{None})==1 for j in range(step)):
                        z=sum(g for j,g in enumerate(gs) if 1 in vals[j%step::step])
                        break
                else:
                    for j,g in enumerate(gs):
                        if u&g and vals[min((i for i,v in enumerate(vals) if v!=None),key=lambda i:abs(i-j))]:
                            z|=g
            add(c+len(gs),z,u,tag,not u)
    h.sort(key=lambda a:a[0])
    best=h[0]
    alts=[]
    for a in h[1:]:
        if a[0]>best[0]+5:break
        if a[1]!=best[1]:alts.append(a)
        if len(alts)>=4:break
    return best,alts

def decide(xs,ys):
    n=len(xs)
    bins=[0]*4
    diffs=[0]*4
    for j,(x,y) in enumerate(zip(xs,ys)):
        bins[y]|=B[x]
        for i in range(j):
            diffs[y^ys[i]]|=B[x^xs[i]]
    obs=sum(bins)
    live=[i for i,z in enumerate(bins) if z]
    mode=max(live,key=lambda i:bins[i].bit_count())
    if len(live)==1:
        return bytes([mode])*256,False,'常量，单点例外无法排除',[],[]
    joint=projections(diffs[1]|diffs[2]|diffs[3])
    masks={}
    for i in (1,2,3):
        a=sum(bins[j] for j in U4 if (i&j).bit_count()&1)
        if a and a!=obs and a not in masks and obs^a not in masks:
            masks[a]=i
    piv=gf(xs)
    affine={}
    for a in P:
        affine[a&obs]=a
        affine[(F^a)&obs]=F^a
    corrections=[]
    if n<=48:
        for a in masks:
            if a in affine:
                # Carry from a sum modulo four is the pairwise product sum.
                low=affine[a]
                m=sum(i for i in S if bool(low&B[i])!=bool(low&1))
                carry=truth(lambda x:(x&m).bit_count()&2)
                corrections.append((carry,11,'进位'))
        corrections.extend((a,14,'一项二次') for a in Q)
        if n>=20:corrections.extend((a^b,18,'两项二次') for i,a in enumerate(Q) for b in Q[:i])
    arms=[]
    for p,i in masks.items():
        diff=0
        for j in (1,2,3):
            if (i&j).bit_count()&1:diff|=diffs[j]
        best,alts=arm(p,obs,piv,projections(diff),affine,corrections)
        arms.append((best,alts,i))
    arms.sort(key=lambda a:a[0][0])
    chosen=arms[:2 if len(live)>2 else 1]
    # Decode the two cheapest linearly independent contrasts.
    def encode(j):
        return sum(((j&i).bit_count()&1)<<k for k,(_,_,i) in enumerate(chosen))
    lookup=[mode]*4
    for j in live:lookup[encode(j)]=j
    zz=[a[1] for a,_,_ in chosen]+[0]
    tab=bytes(lookup[bool(zz[0]&b)+2*bool(zz[1]&b)] for b in B)
    cost=sum(a[0] for a,_,_ in chosen)
    desc='+'.join(a[3] for a,_,_ in chosen)
    full=all(a[4] for a,_,_ in chosen)
    unique=all(not alt or alt[0][0]>a[0]+2 for a,alt,_ in chosen)
    probes=[]
    for a,alt,_ in chosen:
        if a[2]:probes.append((a[2],12 if a[3].startswith(('区间','合取')) else 4))
        for other in alt:probes.append((a[1]^other[1],3))
    fragile=any(a[3].startswith('树') and a[5]>=3 for a,_,_ in chosen)
    if len(piv)<37 and n>=24:
        independent=0
        for x in U:
            r=ROWS[x]
            for j,(c,_) in reversed(piv):
                if r>>j&1:r^=c
            if r:independent|=B[x]
        probes.append((independent,2))
    candidates=[]
    for m in joint[:10]:
        k=m.bit_count()
        tested=expand(obs,m)
        filled=tested.bit_count()>>(8-k)
        price=COST[k]+(filled+.48*((1<<k)-filled))*len(chosen)
        candidates.append((price,m,tested,filled))
    candidates.sort()
    covers=[]
    if candidates:
        price,m,tested,filled=candidates[0]
        if price<=cost+6 or (n<24 and len(candidates)<=6):
            covers=[(a,t) for _,a,t,_ in candidates[:5] if t!=F]
        if price<=cost+1.5 and (tested==F or not full or price<cost-3):
            ex=[expand(z,m) for z in bins]
            tab=bytes(next((j for j,z in enumerate(ex) if z&b),tab[x]) for x,b in enumerate(B))
            desc='联合开关%02x，覆盖%d/%d'%(m,filled,1<<m.bit_count())
            full=tested==F
            unique=len(candidates)==1
            fragile=False
            cost=price
            if unique and full:probes=[]
    # Probe the last untested branch of a possible decision list.
    area=F
    for depth in range(8):
        remain=area&obs
        if sum(bool(b&remain) for b in bins)<=1:break
        option=0
        for d in D:
            for side in (d,F^d):
                part=side&remain
                if part.bit_count()<=option.bit_count() or not part:continue
                if any(part&b==part for b in bins):
                    option=part
                    split=side
        if not option:break
        area &= ~split
        if depth>=2 and area.bit_count()<=32:
            probes.append((area,6))
    # A dense affine rule was particularly vulnerable to unseen overrides in
    # development. Do not certify it on compression alone.
    if len(chosen)==2 and all(a[1]&obs in affine for a,_,_ in chosen) and not desc.startswith('联合'):
        fragile=True
    use=not fragile and full and unique and n*len(chosen)-cost>=14 and min(bins[i].bit_count() for i in live)>=2
    return tab,use,desc,probes,covers

U4=range(4)
def choose(xs,probes,covers,limit):
    left=F^sum(B[x] for x in xs)
    weights=[0]*256
    for mask,w in probes:
        for x in bits(mask&left):weights[x]+=w
    # Penalize clustered experiments using the cube metric.
    for x in xs:
        for i in S:weights[x^i]-=1
    if len(xs)<24:
        for m,t in covers:
            if m.bit_count()>4:continue
            for x in bits(left&t):
                weights[x]+=2
    pick=[]
    for _ in range(limit):
        best=-10000
        for x in ORDERX:
            if not B[x]&left:continue
            value=weights[x]+sum(18 if j==0 else 8 for j,(_,seen) in enumerate(covers) if not B[x]&seen)
            if value>best:best=value;win=x
        pick.append(win)
        left^=B[win]
        for i in S:weights[win^i]-=2
        for j,(m,t) in enumerate(covers):
            if not B[win]&t:covers[j]=(m,t|expand(B[win],m))
    return pick

def learn(ask,emit):
    xs=[];ys=[]
    probes=[];covers=[]
    old=None
    for end in (14,19,24,34,41,48,64,80,96):
        todo=START[:end] if not xs else choose(xs,probes,covers,end-len(xs))
        bad=0
        for x in todo:
            y=ask(x)
            if old is not None and y!=old[x]:bad+=1
            xs.append(x);ys.append(y)
        tab,use,desc,probes,covers=decide(xs,ys)
        if end in (24,48,96):
            stable=bad==0 or (end>=48 and bad<=2)
            emit(tab,bool(use and stable),desc+'。最近%d点推翻前猜%d处，冲突即重选。'%(len(todo),bad))
        old=tab
