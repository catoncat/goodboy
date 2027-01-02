"""Finite, refutable partitions and interpolation on the Boolean cube."""

X=range(256)
B=tuple(1<<x for x in X)
ALL=(1<<256)-1
M=sorted(X,key=int.bit_count)
# For an observed contrast d, possible supports must intersect d.
H=tuple(sum(B[m] for m in X if d&m) for d in X)
P=tuple(bytes(x&m for x in X) for m in X)
F=tuple(sum(B[x] for x in X if x&m==m) for m in M)
ROW=tuple(sum(B[i] for i,m in enumerate(M[:93]) if x&m==m) for x in X)
# Identifying a direction with its inverse leaves 3272 nontrivial directions.
def directions():
    for m in M:
        if m.bit_count()<2:continue
        for s in range(1<<(m.bit_length()-1)):
            if s&m==s:yield (m,s,bytes(((x^s)&m).bit_count() for x in X))
DIR=tuple(directions())
ORDER=tuple(sorted(X,key=lambda x:((x*2654435761&0xffffffff)^((x*39561)**2 & 0xffffffff))))
WALSH=tuple((sum(B[x] for x in X if (x&m).bit_count()&1),m) for m in M)
def peel(obs,choices,plans):
    # Learn a new coordinate for a branch, using its own conditional contrasts.
    # Peel off a homogeneous affine halfspace, then re-solve inside the rest.
    active=sum(B[x] for x in obs)
    groups=[sum(B[x] for x,y in obs.items() if y==j) for j in range(4)]
    domain=ALL;price=0;table=bytearray(256);label=[];probes=[]
    while active.bit_count()>=8 and len(label)<5:
        surfaces=[]
        for y,g in enumerate(groups):
            g&=active
            if g.bit_count()<3:continue
            other=active^g
            if not other:
                for x in X:
                    if B[x]&domain:table[x]=y
                choices.append((price+2,bytes(table),'条件'+'/'.join(label),len(obs)>=max(36,price*2)))
                plans.extend(probes)
                return
            if g.bit_count()*4<active.bit_count():continue
            for val,m in WALSH:
                if not m:continue
                if not val&other:face=val
                elif val&other==other:face=ALL^val
                else:continue
                cnt=(face&g).bit_count()
                if cnt<3:continue
                cost=6 if m.bit_count()==1 else 12
                surfaces.append((cnt*12//cost,-cost,cnt,-m,face,y))
        if not surfaces:break
        _,neg,c,negm,face,y=max(surfaces)
        if c*5<active.bit_count():break
        price-=neg
        for x in X:
            if B[x]&face&domain:table[x]=y
        label.append('%02x'%(-negm))
        domain&=~face;active&=~face
    if not label or not active:return
    rows=[(x,y) for x,y in obs.items() if B[x]&domain]
    # Discard variables that have become irrelevant in the remaining region.
    valids=ALL
    for x,y in rows:
        for u,v in rows:
            if y!=v:valids&=H[x^u]
    m=next(m for m in M if valids&B[m])
    a=P[m];d={a[x]:y for x,y in rows}
    fallback=max(d.values(),key=list(d.values()).count)
    for x in X:
        if B[x]&domain:table[x]=d.get(a[x],fallback)
    size=1<<m.bit_count()
    if len(d)<size:
        space=bytes(a[x] if B[x]&domain else next(iter(d)) for x in X)
        probes.append((space,set(d),12))
    cost=price+size*2+(5 if m else 0)
    if cost<100:
        choices.append((cost,bytes(table),'条件'+'/'.join(label)+'余%02x'%m,
                        len(d)==size and len(obs)>=max(40,2*cost) and len(rows)>=size*2))
        if cost<=min(q[0] for q in choices)+6:plans[:0]=probes
def repair(obs,choices):
    # Try a change of coordinates: subtract a parity field, then find a
    # subcube covering exactly the residual. Test its one-step boundaries.
    seen=sum(B[x] for x in obs)
    ts=[];weight=0
    for bit in (1,2):
        pos=sum(B[x] for x in obs if obs[x]&bit)
        k,val,m=min((((val&seen)^pos).bit_count(),val,m) for val,m in WALSH)
        h,v,j=min((((val&seen)^(seen^pos)).bit_count(),val,m) for val,m in WALSH)
        if h<k:k,val,m=h,v^ALL,j
        if k>len(obs)//5:return []
        weight+=bool(m);ts.append(val)
    a,b=ts
    err={x:obs[x]^((a>>x&1)+2*(b>>x&1)) for x in obs}
    exc=[x for x in obs if err[x]]
    if not exc or len({err[x] for x in exc})!=1:return []
    anchor=exc[0];mask=255
    for x in exc:mask&=~(x^anchor)
    if any(not err[x] and not (x^anchor)&mask for x in obs):return []
    delta=err[anchor]
    tab=bytes(((a>>x&1)+2*(b>>x&1))^(0 if (x^anchor)&mask else delta) for x in X)
    probes=[anchor^(1<<j) for j in range(8) if anchor^(1<<j) not in obs]
    choices.append((10+weight*8+mask.bit_count(),tab,'仿射余差立方%02x'%mask,not probes and len(obs)>=40 and len(exc)>=2))
    return probes
def unpack(a):
    return bytes((a>>x)&1 for x in X)
def join(a,b):
    return bytes(u+2*v for u,v in zip(a,b))
def poly(obs):
    # Row-reduce over GF(2) with the two outputs as packed right sides.
    rows={}; bad=0
    for x,y in obs.items():
        r=ROW[x]
        while r:
            p=r&-r
            if p not in rows:rows[p]=(r,y);break
            a,b=rows[p];r^=a;y^=b
        else:bad|=y
    coef=[0,0];v=[0,0]
    for p in sorted(rows,reverse=True):
        r,y=rows[p]
        for j in (0,1):
            if ((y>>j)^(coef[j]&r).bit_count())&1:
                coef[j]|=p;v[j]^=F[p.bit_length()-1]
    return [(coef[j],v[j],bad>>j&1) for j in (0,1)]+[(coef[0]^coef[1],v[0]^v[1],bool(bad))]
def modular(obs,mod):
    # Use unit pivots over Z/4 or ordinary field elimination modulo 3.
    rows={}
    for x,y in obs.items():
        if y>=mod:return
        r=[1]+[(x>>j)&1 for j in range(8)]+[y]
        for i in range(9):
            t=r[i]
            if not t:continue
            if i not in rows:
                if mod==4 and t==2:break
                rows[i]=r if t==1 else [(a*t)%mod for a in r]
                break
            r=[(a-t*b)%mod for a,b in zip(r,rows[i])]
        else:
            if r[9]:return
        if len(rows)==9:break
    if len(rows)<9:return
    w=[0]*9
    for i in range(8,-1,-1):
        r=rows[i];w[i]=(r[9]-sum(a*b for a,b in zip(w,r)))%mod
    t=[w[0]]
    for a in w[1:]:t.extend([(b+a)%mod for b in t])
    if all(t[x]==y for x,y in obs.items()):return bytes(t)
def learn(ask,emit):
    directions_left=DIR
    obs={};ok=[ALL]*4;ds=set()
    def measure(x):
        y=ask(x)
        for u,v in obs.items():
            if v==y:continue
            d=u^x; c=v^y
            if (d,c) in ds:continue
            ds.add((d,c));h=H[d];ok[0]&=h
            if c&1:ok[1]&=h
            if c&2:ok[2]&=h
            if c!=3:ok[3]&=h
        obs[x]=y
    for x in (0,255,18,73,164,222,101,49,137,116,42,199,157,88,187,6):measure(x)
    def infer(n):
        nonlocal directions_left
        xs=list(obs);ys=list(obs.values())
        bits=[ys]+[[(y&j).bit_count()&1 for y in ys] for j in (1,2,3)]
        plans=[];choices=[];pc=poly(obs);part=[]
        for j in range(4):
            v=bits[j]; default=max(v,key=v.count)
            sel=ok[j];k=next(m for m in M if sel&B[m]).bit_count()
            best=1e6;opts=[]
            for m in M:
                if m.bit_count()>k:break
                if not sel&B[m]:continue
                a=P[m];d={a[x]:y for x,y in zip(xs,v)}
                size=1<<k;miss=size-len(d)
                score=(2 if not j else 1)*size+5+k+miss*1.5
                if score<best:best=score
                opts.append((score,m,d))
                if len(opts)>=10:break
            opts.sort(key=lambda u:u[0])
            score,m,d=opts[0];a=P[m];full=len(d)==1<<k
            t=bytes(d.get(z,default) for z in a)
            if not j:
                joint=m;covered=full
                choices.append((score,t,'投影%02x'%m,full and len(opts)==1 and n>=1.35*(1<<k)+2))
            else:
                coef,b,bad=pc[j-1];deg=M[max(0,coef.bit_length()-1)].bit_count()
                cost=(1,9,37,93)[deg] if deg<=3 else 300
                if not bad and cost<score and (deg<=1 or n>=cost):
                    score=cost;t=unpack(b);full=n>=cost+8
                    name='GF2^%d'%deg
                else:
                    full=full and len(opts)==1 and n>=size*1.35+2;name='位%02x'%m
                part.append((score,t,name,full))
            if size<=128 and (not j or score>9) and k<=n.bit_length()+1:
                for s,u,g in opts[:3]:
                    if s>best+5:continue
                    plans.append((P[u],set(g), (11 if j==0 and k<=5 else 3) if len(g)<size else 0))
        for i,j in ((0,1),(0,2),(1,2)):
            s,a,na,ca=part[i];r,b,nb,cb=part[j]
            if j==2:
                c=bytes(x^y for x,y in zip(a,b))
                if i:a,b=c,a
                else:b=c
            choices.append((s+r,join(a,b),na+'+'+nb,ca and cb))
        if min(u[0] for u in choices)>17:
            for mod in (4,3):
                t=modular(obs,mod)
                if t:choices.append((17,t,'加权模%d'%mod,n>=24))
        # Test one-dimensional step functions and actively bisect their frontiers.
        cuts=[];last=None
        for x in sorted(xs):
            if last is not None and obs[last]!=obs[x]:cuts.append((last,x))
            last=x
        force=[]
        if 0<len(cuts)<=4 and n>=16:
            arr=bytearray(256);lo=0
            for l,h in cuts:
                mid=(l+h+1)//2
                if h-l>1:force.append(mid)
                arr[lo:mid]=bytes([obs[l]])*(mid-lo);lo=mid
            arr[lo:]=bytes([obs[255]])*(256-lo)
            choices.append((3+9*len(cuts),bytes(arr),'分段%d'%len(cuts),not force and n>=32))
        if min(u[0] for u in choices)>12:
            probes=repair(obs,choices)
            if probes and choices[-1][0]<=min(u[0] for u in choices)+3:force=probes
        if min(u[0] for u in choices)>18:
            survivors=[]
            for m,s,a in directions_left:
                d=[-1]*9
                for x,y in obs.items():
                    u=a[x]
                    if d[u]<0:d[u]=y
                    elif d[u]!=y:break
                else:
                    survivors.append((m,s,a))
                    if len(choices)>16:continue
                    k=m.bit_count();miss=d[:k+1].count(-1)
                    cost=12+2*k+miss*3
                    if cost>min(q[0] for q in choices)+6:continue
                    if miss:plans.insert(0,(a,{u for u in range(k+1) if d[u]>=0},15))
                    levels=[i for i in range(k+1) if d[i]>=0]
                    for u in range(k+1):
                        if d[u]<0:d[u]=d[min(levels,key=lambda i:abs(i-u))]
                    t=a.translate(bytes(d[:k+1])+bytes(255-k))
                    choices.append((cost,t,'计数%02x^%02x'%(m,s),not miss and n>=32))
            directions_left=survivors
        if min(q[0] for q in choices)>16:
            peel(obs,choices,plans)
        choices.sort(key=lambda u:u[0])
        score,t,name,trust=choices[0]
        # Counterexample tests: query rival completions and unobserved cells.
        rivals=[v for s,v,_,_ in choices[1:] if s<=score+10 and v!=t]
        use=trust and not (len(set(ys))==2 and score<=10) and not rivals and len(set(ys))>1 and min(ys.count(v) for v in set(ys))>=2
        # A good fit can hide a weak switch. Challenge a purported symmetry
        # by flipping all omitted axes while preserving a boundary cell.
        if len(set(ys))==2 and covered and not force and 2<=joint.bit_count()<=5:
            outside=255^joint
            tried={x&joint for x in obs if x^outside in obs}
            for x,y in obs.items():
                z=x&joint
                if z in tried:continue
                if any(t[x^(1<<i)]!=y for i in range(8)):
                    force.append(x^outside);tried.add(z)
            if n<=48 and ('位' in name or '投影' in name):use=False
        return t,use,name,plans,rivals,force
    t,use,name,plans,rivals,force=infer(16)
    for end in (20,24,34,42,48,64,80,96):
        start=len(obs);prev=name;errors=0
        plans=[p for p in plans if p[2]][:9]
        # A frontier that is already exhausted should stop consuming trials.
        if use and not rivals:plans=[]
        pool=[x for x in ORDER if x not in obs]
        for i in range(end-start):
            if force:
                x=force.pop()
                pool.remove(x)
                for a,d,w in plans:d.add(a[x])
            elif plans or rivals:
                x=max(pool,key=lambda x:sum(w for a,d,w in plans if a[x] not in d)+sum(4 for r in rivals if t[x]!=r[x]))
                for a,d,w in plans:d.add(a[x])
                rivals=[r for r in rivals if t[x]==r[x]]
                pool.remove(x)
            else:x=pool.pop(0)
            measure(x);errors+=t[x]!=obs[x]
        t,use,name,plans,rivals,force=infer(end)
        if end in (24,48,96):
            if end==24 and errors>0 and not name.startswith('加权'):use=False
            if end<=48 and len(set(obs.values()))==2 and (errors or '位' in name):use=False
            if end<=48 and name.startswith('投影') and max(list(obs.values()).count(y) for y in set(obs.values()))>end*.49 and int(name[2:],16).bit_count()>=3:use=False
            emit(t,use,name+'；上轮'+prev+'在新增%d点错%d，冲突即淘汰；相近异表%d'%(end-start,errors,len(rivals)))
