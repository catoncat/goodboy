"""Finite experiments on the 8-cube. All globals are fixed design data."""
X=range(256)
B=tuple(1<<i for i in range(8))
P=tuple(sorted(X,key=int.bit_count))
D=tuple(sum(1<<i for i,m in enumerate(P) if d&m) for d in X)
PC=bytes(x.bit_count() for x in X)
SEED=(127,184,148,233,17,206,38,243,60,219,26,196,173,43,67,86,254,93,72,112,151,129,170,101)
# Translation of local pair statistics: count matching neighbours and changes.
LOCAL=tuple(bytes(((x^z)&((x^z)>>d)).bit_count() for x in X) for d in (1,2,4) for z in X)
def _design():
    # Each 8-bit lane holds a partition index. Opposite centres give the same fibres.
    spec=[]
    for m in P:
        if m.bit_count()<3:continue
        for z in range(1<<(m.bit_length()-1)):
            if not z&~m:spec.append((m,z))
    for p in range(3,41):spec.append((0,p))
    spec.extend((-1,i) for i in range(len(LOCAL)))
    mask=int.from_bytes(b'\1'*len(spec),'little')
    planes=[]
    for x in X:
        row=int.from_bytes(bytes(PC[(x^z)&m] if m>0 else (x%z if not m else LOCAL[z][x]) for m,z in spec),'little')
        planes.append(tuple((row>>i)&mask for i in range(6)))
    return tuple(spec),mask,tuple(planes)
SPEC,ALL,PLANES=_design()
LUT=tuple(bytes(x&m for x in X) for m in X)
TERMS=tuple(m for m in P if PC[m]<=2)
QUAD=tuple(sum(1<<i for i,m in enumerate(TERMS) if x&m==m) for x in X)
PARITY=tuple(bytes(PC[x&m]&1 for x in X) for m in X)
TIES=tuple(sorted(X,key=lambda x:((x*173+17)&255)^((x*71+9)&255)^(x>>1)))
PAIR=((0,1),(0,2),(0,3),(1,2),(1,3),(2,3))
CUTS=(3,5,6)
CUTTABLE={c:bytes((c>>i)&1 for i in range(4)) for c in CUTS}
DEC={(a,b):bytes(next(i for i in range(4) if ((a>>i)&1)+2*((b>>i)&1)==j)
                  for j in range(4)) for a in CUTS for b in CUTS if a!=b}
FILL=bytes(256)
def _solve(xs,ys,rows,rank):
    basis={}
    for x,y in zip(xs,ys):
        v=rows[x]
        while v:
            h=v.bit_length()-1
            if h not in basis:
                basis[h]=v,y
                break
            w,z=basis[h];v^=w;y^=z
        else:
            if y:return
    if len(basis)!=rank:return
    a=b=0
    for i in range(rank):
        v,y=basis[i]
        a|=((y^(a&v).bit_count())&1)<<i
        b|=(((y>>1)^(b&v).bit_count())&1)<<i
    return a,b
LINE=tuple(1+2*x for x in X)
def _linear(v):
    return PARITY[v>>1].translate(b'\1\0'+bytes(254)) if v&1 else PARITY[v>>1]

def _partition(rows,xs,ys,default,k,mode,code):
    f=dict(zip(map(rows.__getitem__,xs),ys))
    h=bytearray([default])*256
    for j,y in f.items():h[j]=y
    if mode=='count':
        for j in range(k):
            if j not in f:
                for p in (1,2,3,4):
                    if len(f)>=2*p and all(f[t]==f[s] for t in f for s in f if (t-s)%p==0) and any((t-j)%p==0 for t in f):
                        h[j]=next(f[t] for t in f if (t-j)%p==0)
                        break
                else:h[j]=f[min(f,key=lambda t:abs(t-j))]
    unknown=k-len(f)
    return code,rows.translate(h),mode,rows if unknown else None, f if unknown else None,unknown

def _parts(live,sym,xs,ys,base,colors):
    # Price the coordinate address and the number of independent output values.
    a=[];cost=1 if colors==2 else 1.65
    if live:
        j=(live&-live).bit_length()-1
        n=PC[P[j]]
        for _ in range(7):
            if not live:break
            low=live&-live;live-=low;m=P[low.bit_length()-1]
            if PC[m]>n:break
            a.append(_partition(LUT[m],xs,ys,base,1<<n,'mask',5+cost*(1<<n)))
    ns=np=0
    while sym and ns<7 and np<4:
        bit=sym&-sym;sym-=bit;m,z=SPEC[(bit.bit_length()-1)//8]
        if m<0:
            r=LOCAL[z]
            k=max(r)+1
            a.append(_partition(r,xs,ys,base,k,'local',15+cost*k))
            ns+=1
        elif m:
            r=bytes(PC[(x^z)&m] for x in X)
            k=PC[m]+1
            a.append(_partition(r,xs,ys,base,k,'count',9+.5*k+cost*k))
            ns+=1
        else:
            a.append(_partition(bytes(x%z for x in X),xs,ys,base,z,'period',6+cost*z))
            np+=1
    return a

def _interval(xs,ys):
    pairs=sorted(zip(xs,ys));c=1; gaps=[];h=bytearray(256)
    x0=0;y0=pairs[0][1]
    for x,y in pairs:
        if y!=y0:
            mid=(x0+x+1)//2
            if x>x0+1:gaps.append(mid)
            h[x0:mid]=bytes([y0])*(mid-x0)
            h[mid:x]=bytes([y])*(x-mid)
            c+=1
        else:h[x0:x]=bytes([y])*(x-x0)
        x0=x;y0=y
    h[x0:]=bytes([y0])*(256-x0)
    return (c-1)*8+3,bytes(h),'interval',None,gaps,len(gaps)

def _tree(xs,ys):
    # Grow small conditional projections by minimizing child impurity.
    out=bytearray(256)
    leaves=[]
    nodes=0
    def rec(data,domain,left):
        nonlocal nodes
        nodes+=1
        if len(set(y for x,y in data))==1:
            leaves.append((len(domain),len(data),domain))
            y=data[0][1]
            for x in domain:out[x]=y
            return
        best=1e9
        for b in left:
            a=[0]*4;c=[0]*4
            for x,y in data:(a if x&b else c)[y]+=1
            na=sum(a);nc=sum(c)
            if na and nc:
                val=-sum(v*v for v in a)/na-sum(v*v for v in c)/nc
                if val<best:best=val;split=b
        rest=[b for b in left if b!=split]
        for t in (0,split):
            rec([(x,y) for x,y in data if x&split==t],[x for x in domain if x&split==t],rest)
    rec(list(zip(xs,ys)),X,B)
    tried=set(xs)
    tail=[x for size,_,domain in sorted(leaves) if size<=32 for x in domain if x not in tried]
    return nodes*2.8,bytes(out),'tree',None,tail,0

def _ordinal(xs,ys):
    # Fit one direction shared by the ordered cuts. Reject inconsistent directions.
    cuts=sorted(set(ys))
    labels={y:i for i,y in enumerate(cuts)}
    k=len(cuts)-1
    data=[(x,labels[y]) for x,y in zip(xs,ys)]
    w=[0]*8;edges=[0]*k
    for it in range(55):
        errors=0
        for x,y in data:
            score=0
            for i,b in enumerate(B):
                score+=w[i] if x&b else -w[i]
            if y and score<=edges[y-1]:
                edges[y-1]-=4;sgn=1
            elif y<k and score>=edges[y]:
                edges[y]+=4;sgn=-1
            else:continue
            for i,b in enumerate(B):w[i]+=sgn if x&b else -sgn
            errors+=1
        if not errors:break
        if it==5 and errors>len(xs)*.38:return
    if errors>len(xs)*.15:return
    out=bytearray(256);front=[]
    vals=[-sum(w)]*256
    for x in X:
        if x:
            b=x&-x
            vals[x]=vals[x-b]+2*w[b.bit_length()-1]
        value=vals[x]
        out[x]=cuts[sum(value>e for e in edges)]
        front.append((min(abs(value-e) for e in edges),x))
    for x,y in zip(xs,ys):out[x]=y
    return 28+4*k+errors*2,bytes(out),'ordinal',None,[x for _,x in sorted(front)],errors

def _quotient(xs,ys,base,colors):
    # Build a subspace of translations that still preserve the observed colours.
    score=[0]*256
    for i,x in enumerate(xs):
        y=ys[i]
        for j in range(i):
            d=x^xs[j]
            score[d]+=1 if y==ys[j] else -256
    good=[t for t in X if score[t]>0]
    if len(good)<7:return
    group={0}
    for t in sorted(good,key=score.__getitem__,reverse=True):
        if t not in group and all(score[t^u]>=0 for u in group):
            group.update([t^u for u in group])
    if len(group)<8:return
    rows=bytearray(256)
    for x in X:
        if x in group or rows[x]:continue
        for t in group:rows[x^t]=x
    k=256//len(group)
    return _partition(bytes(rows),xs,ys,base,k,'coset',13+k*(1 if colors==2 else 1.65))

def _guess(xs,ys,ml,sl):
    n=len(xs);colors=len(set(ys));base=max(range(4),key=ys.count)
    if colors==1:return [(2,bytes([base])*256,'constant',None,None,0)]
    live=(1<<256)-1;sym=ALL
    for i in range(6):live&=ml[i];sym&=sl[i]
    pool=_parts(live,sym,xs,ys,base,colors)
    pool.append(_interval(xs,ys))
    lin=_solve(xs,ys,LINE,9)
    if lin:
        a,b=map(_linear,lin)
        pool.append((10 if colors==2 else 18,bytes(x+2*y for x,y in zip(a,b)),'xor',None,None,0))
    if colors>=3:
        cuts={}
        for cut in CUTS:
            v=bytes(ys).translate(CUTTABLE[cut]+bytes(252))
            lm=(1<<256)-1;sm=ALL
            for i,(u,w) in enumerate(PAIR):
                if (cut>>u^cut>>w)&1:lm&=ml[i];sm&=sl[i]
            choices=_parts(lm,sm,xs,v,int(sum(v)*2>n),2)
            line=_solve(xs,v,LINE,9)
            if line:
                coef=line[0]
                choices.append((9,_linear(coef),'xor',None,None,0))
                # Lift the low parity bit to arithmetic in Z/4.
                if cut==5 and not lin:
                    sums=bytes(PC[x&(coef>>1)]+(1-(coef&1)) for x in X)
                    high=[((y-sums[x])%4)>>1 for x,y in zip(xs,ys)]
                    co=_solve(xs,high,LINE,9)
                    if co:
                        q=_linear(co[0])
                        pool.append((19,bytes((s+2*t)&3 for s,t in zip(sums,q)),'mod4',None,None,0))
            cuts[cut]=min(choices,key=lambda h:h[0])
        for a,b in ((3,5),(3,6),(5,6)):
            p,q=cuts[a],cuts[b];dec=DEC[a,b]
            if p[0]+q[0]<110:
                tb=bytes(dec[x+2*y] for x,y in zip(p[1],q[1]))
                h=p if p[5] else q
                pool.append((p[0]+q[0]+1,tb,p[2]+'+'+q[2],h[3],h[4],p[5]+q[5]))
    if n>=40 and not lin:
        co=_solve(xs,ys,QUAD,37)
        if co:
            a,b=co
            pool.append((37 if colors==2 else 67,bytes(((x&a).bit_count()&1)+2*((x&b).bit_count()&1) for x in QUAD),'degree2',None,None,0))
    if min(t[0] for t in pool)>20:pool.append(_tree(xs,ys))
    best=min(h[0] for h in pool)
    if n>=34 and best>=26:
        item=_quotient(xs,ys,base,colors)
        if item:pool.append(item)
    if n>=24 and best>=34 and not any(h[2]=='degree2' for h in pool):
        item=_ordinal(xs,ys)
        if item:pool.append(item)
    pool.sort(key=lambda p:p[0])
    return pool

def learn(ask,emit):
    xs=[];ys=[];pending=set(X)
    hist=[[] for _ in range(4)]
    ml=[(1<<256)-1]*6;sl=[ALL]*6
    order=list(SEED)
    checks=0;prev=None;errors=0
    for goal in (18,24,32,40,48,60,72,84,96):
        for x in order[:goal-len(xs)]:
            y=ask(x)
            if prev is not None and prev[x]!=y:errors+=1
            xs.append(x);ys.append(y);pending.remove(x)
            u,v,w,a,b,c=PLANES[x]
            for i,(l,r) in enumerate(PAIR):
                if y!=l and y!=r:continue
                m=ml[i];s=sl[i]
                for t in hist[r if y==l else l]:
                    m&=D[x^t]
                    if s:
                        U,V,W,A,H,C=PLANES[t]
                        s&=(u^U)|(v^V)|(w^W)|(a^A)|(b^H)|(c^C)
                ml[i]=m;sl[i]=s
            hist[y].append(x)
        pool=_guess(xs,ys,ml,sl)
        code,tb,kind,rows,seen,miss=pool[0]
        checks=(checks+goal-last if prev==tb else 0) if prev is not None else 0
        changed=errors
        prev=tb;last=goal;errors=0
        rivals=[h for h in pool[1:] if h[0]<=code+4 and h[1]!=tb]
        if goal in (24,48,96):
            stable=checks>=8 or (goal==24 and checks==6 and (kind in ('xor','mod4','period') or (kind=='mask' and len(set(ys))>=3 and min(len(g) for g in hist if g)>=3)))
            adopt=not miss and not rivals and kind not in ('tree','constant','ordinal') and stable and min(len(g) for g in hist if g)>=2
            if kind=='mask' and goal==24 and any(h[2]=='interval' and h[0]<=30 for h in pool):adopt=False
            if kind=='interval':adopt=adopt and goal==96 and checks>=12
            reason='未定组' if kind!='ordinal' else '末轮约束冲突'
            emit(tb,adopt,'%s，代价%.1f，%s%d，近价异表%d。上一轮预测被反驳%d次，整表连续%d次测量未改。观测外仍可能有例外。'%(kind,code,reason,miss,len(rivals),changed,checks))
        if goal==96:break
        order=[];future=[x for x in TIES if x in pending]
        if goal==18:future=[x for x in SEED[18:] if x in pending]+[x for x in future if x not in SEED]
        if goal>18 and goal<48:
            # Include extreme settings as witnesses against apparently simple rules.
            future=[x for x in (0,255,85,170) if x in pending]+[x for x in future if x not in (0,255,85,170)]
        if kind=='interval':order.extend(seen[:12])
        if kind in ('tree','ordinal') and goal>=24:
            order.extend([x for x in seen if x in pending][:6])
        if (kind not in ('constant','interval','period','mask','mod4','xor') or (kind=='mask' and len(set(ys))==2)) and min(len(g) for g in hist if g)<=2:
            rare=min((g for g in hist if g),key=len)
            for b0 in B:
                pt=rare[0]^b0
                if pt in pending and pt not in order:order.append(pt)
        if rows is not None:
            covered=set(seen)
            for x in future:
                if rows[x] not in covered and x not in order:
                    order.append(x);covered.add(rows[x])
        # Avoid spending the whole batch on an incomplete explanation if several
        # incompatible partitions are still cheap. Test their contradictions first.
        witnesses=[]
        for r in rivals[:5]:
            for x in future:
                if tb[x]!=r[1][x] and x not in order and x not in witnesses:
                    witnesses.append(x);break
        if miss>=6 and goal>=24:order=witnesses[:3]+order+witnesses[3:]
        else:order.extend(witnesses)
        for x in future:
            if len(order)>=16:break
            if x not in order:order.append(x)
