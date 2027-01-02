"""Adaptive interrogation of a small truth table. No state from other runs."""
_X = bytes(range(256))
_W = bytes(i.bit_count() for i in _X)
_M = sorted(_X,key=_W.__getitem__)
_ONE = bytes([1])*256
_ZERO = bytes(256)
def _features():
    # Each column is a partition of the cube into exchangeable cells.
    ps = []
    for m in _M:
        ps.append((_W[m],m,bytes(x&m for x in _X)))
    shells = []
    for m in _M:
        if m.bit_count()<2:
            continue
        a = m ^ (1 << (m.bit_length()-1))
        s = a
        while True:
            shells.append((m,s,bytes(_W[(x^s)&m] for x in _X)))
            if not s: break
            s=(s-1)&a
    return tuple(ps),tuple(shells)
_P,_S = _features()
_MASKS = tuple(m for m in _M if _W[m]<=3)
_COL = tuple(sum(1<<x for x in _X if x&m==m) for m in _MASKS)
_ROW = tuple(sum(1<<i for i,m in enumerate(_MASKS) if x&m==m) for x in _X)
_ORDER = tuple(sorted(_X,key=lambda x: ((x*119+71)**3*1777)%65537))
# A strength-three array followed by points that break its linear dependencies.
_START = tuple(sum(((_W[i&j]&1)^(i>>3))<<j for j in range(8)) for i in range(16))
def _bits(n):
    return bytes((n>>x)&1 for x in _X)
def _xor(a,b):
    return (int.from_bytes(a,'little')^int.from_bytes(b,'little')).to_bytes(256,'little')
def _poly(xs, ys):
    # Reduce observations once; a contradiction can increase the required degree.
    piv={}
    for x,y in zip(xs,ys):
        a=_ROW[x]
        while a:
            low=a&-a
            if low not in piv:
                piv[low]=a,y
                break
            b,v=piv[low]
            a^=b
            y^=v
        if not a and y: return None
    z=tab=0
    for low in sorted(piv,reverse=True):
        a,y=piv[low]
        if ((a&z).bit_count()^y)&1:
            z|=low
            tab^=_COL[low.bit_length()-1]
    deg=_W[_MASKS[max(0,z.bit_length()-1)]]
    return deg,z,_bits(tab),len(piv)

def _tree(xs,ys):
    # Binary splits with the smallest within-child disagreement.
    def rec(rows,region):
        n=len(rows)
        c=sum(ys[x] for x in rows)
        if c==0 or c==n:
            if c: 
                for x in region: tab[x]=1
            return 1
        best=0
        split=0
        for m in (1,2,4,8,16,32,64,128):
            sub=[x for x in rows if x&m]
            k=len(sub)
            if k and k<n:
                gain=(n*sum(ys[x] for x in sub)-k*c)**2/(k*(n-k))
                if gain>best or not split:
                    best=gain
                    split=m
        return (rec([x for x in rows if x&split],[x for x in region if x&split])+
                rec([x for x in rows if not x&split],[x for x in region if not x&split]))
    tab=bytearray(256)
    count=rec(xs,_X)
    return count,bytes(tab)

def _span(xs,y,v):
    # Smallest affine flat forced by a color. Grow only from positive witnesses.
    pos=[x for x in xs if y[x]==v]
    if len(pos)<1 or len(pos)>len(xs)//3: return None
    a=pos[0]
    space={0}
    for x in pos[1:]:
        d=x^a
        if d not in space:
            space.update([s^d for s in space])
            if len(space)>64: return None
    if any(y[x]!=v and (x^a) in space for x in xs): return None
    t=bytes(v if (x^a) in space else 1-v for x in _X)
    dim=len(space).bit_length()-1
    return (8+(8-dim)*(dim+1)*.56,t,'仿射子空间%d'%dim,48 if len(pos)>=dim+3 else 100,())

def _peel(xs,seen):
    # A pure face suggests a stopping condition. Challenge its least sampled tail.
    rows=xs
    rest=list(_X)
    tab=bytearray(256)
    tests=[]
    rules=0
    while len(set(seen[x] for x in rows))>1:
        best=0
        for m in (1,2,4,8,16,32,64,128):
            for b in (0,m):
                face=[x for x in rows if x&m==b]
                if len(face)>best and len(set(seen[x] for x in face))==1:
                    best=len(face)
                    split=m,b,seen[face[0]]
        if not best: return None
        m,b,v=split
        rules+=1
        for x in rest:
            if x&m==b: tab[x]=v
        rows=[x for x in rows if x&m!=b]
        rest=[x for x in rest if x&m!=b]
        if len(rows)<=5: tests=rest
    if not rules: return None
    for x in rest: tab[x]=seen[rows[0]]
    cells=[]
    if tests:
        col=bytes(x if x in tests else tests[0] for x in _X)
        cells=[(col,{x:0 for x in tests if x in seen})]
    return (3+4.5*rules,bytes(tab),'优先分支%d'%rules,100,cells)

def _fit(xs,y,bank,pol):
    n=len(xs)
    ys=[y[x] for x in xs]
    c=sum(ys)
    default=int(c*2>n)
    # score, completed table, explanation, independent evidence threshold, test cells
    opts=[]
    def put(cost,t,label,need,cells=()):
        opts.append((cost,t,label,need,cells))
    if c==0 or c==n:
        put(1,_ONE if c else _ZERO,'常量',24)
        return opts
    flat=_span(xs,y,1-default)
    if flat: opts.append(flat)
    if pol:
        d,z,t,rank=pol
        if d==1: put(6+0.2*z.bit_count(),t,'异或',16 if rank>=9 else 100)
        if d==2: put(min(35,9+3*z.bit_count()),t,'二次异或',44 if rank>=37 else 100)
        if d==3: put(min(94,30+4*z.bit_count()),t,'三次异或',100)
    best=9
    for k,m,col in _P:
        if k>best: break
        r={}
        for x in xs:
            if r.setdefault(col[x],y[x])!=y[x]: break
        else:
            best=k
            holes=(1<<k)-len(r)
            t=col.translate(bytes(r.get(i,default) for i in _X))
            put(4+k+(1<<k)*.83+holes*.8,t,'掩码%02x'%m,
                (1<<k)+max(8,k+3) if not holes else 100, (col,r) if holes else ())
    # Reject a partition as soon as a cell gets both colors.
    live=[]
    for m,s,col in bank:
        r={}
        for x in xs:
            if r.setdefault(col[x],y[x])!=y[x]: break
        else:
            live.append((m,s,col))
            k=_W[m]
            holes=k+1-len(r)
            if k<best: continue
            v=[r.get(i) for i in range(k+1)]
            for i in range(k+1):
                if v[i] is None:
                    v[i]=min(r.items(),key=lambda item:abs(item[0]-i))[1]
            changes=sum(a!=b for a,b in zip(v,v[1:]))
            cost=6+k*.8+changes+holes*.9+(s!=0)
            put(cost,col.translate(bytes(v).ljust(256,b"\x00")),'计数%02x^%02x'%(m,s),
                23 if not holes else 100,(col,r) if holes else ())
    bank[:]=live
    if min(o[0] for o in opts)>12:
        leaves,t=_tree(xs,y)
        put(4.3*leaves+1,t,'分支%d'%leaves,12+7*leaves)
    opts.sort(key=lambda o:o[0])
    return opts[:9]

def _translate(xs,seen):
    # If F(x) != F(z), x XOR z cannot be a period. Grow a compatible subgroup.
    bad=bytearray(256)
    for i,x in enumerate(xs):
        v=seen[x]
        for z in xs[:i]:
            if v!=seen[z]: bad[x^z]=1
    dirs=[m for m in _M[1:] if not bad[m]]
    if not dirs: return []
    out=[]
    for seed in dirs[:5]:
        group=[0,seed]
        for d in dirs:
            if d not in group and not any(bad[d^z] for z in group):
                group += [d^z for z in group]
        if len(group)<4: continue
        col=bytearray(256)
        for x in _X:
            if col[x]: continue
            for z in group: col[x^z]=x+1 if x<255 else 255
        col=bytes(col)
        r={col[x]:seen[x] for x in xs}
        size=256//len(group)
        cost=2*size+8-size.bit_length()+2*(size-len(r))
        t=col.translate(bytes(r.get(x,0) for x in _X))
        out.append((cost,t,'平移商%d'%size, max(23,size+12) if len(r)==size else 100,
                    [(col,r)] if len(r)<size else []))
    return out

def _ramps(seen):
    # Infer a cyclic staircase. Each observation clips the possible phase interval.
    if len(set(seen.values()))<3: return []
    opts=[]
    points=list(seen.items())[1:]
    for k in range(1,8):
        unit=1<<k
        mask=4*unit-1
        for slope in range(1,mask+1,2):
            lo=seen[0]*unit
            hi=lo+unit-1
            for x,v in points:
                d=(v*unit-slope*x-lo)&mask
                if d>mask-unit+1: d-=mask+1
                if d>hi-lo: break
                if d+lo+unit-1<hi: hi=d+lo+unit-1
                if d>0: lo+=d
                if lo>hi: break
            else:
                for b in dict.fromkeys(((lo+hi)//2,lo,hi)):
                    t=bytes(((slope*x+b)>>k)&3 for x in _X)
                    opts.append((10+k*1.4,t,'循环阶梯×%d/%d'%(slope,unit),24 if lo==hi else 100,[]))
            if len(opts)>12: return opts
    return opts

def _factor(xs,seen):
    # Two unknown lookup tables on complementary groups. Each observed entry
    # connects two vertices. A cycle is an independent contradiction test.
    opts=[]
    for m in range(1,128):
        k=_W[m]
        if k<3 or k>5: continue
        r=255^m
        piv={}
        for x in xs:
            a=(1<<(x&m))|(1<<(256+(x&r)))
            y=seen[x]
            while a:
                i=a.bit_length()
                if i not in piv:
                    piv[i]=a,y
                    break
                b,z=piv[i]
                y^=z
                a^=b
            if not a and y: break
        else:
            need=(1<<k)+(1<<(8-k))-1
            holes=need-len(piv)
            if holes>8 or len(xs)-len(piv)<6: continue
            vals=[0]*512
            comp=list(range(512))
            for i in sorted(piv):
                a,y=piv[i]
                j=(a&-a).bit_length()-1
                vals[i-1]=y^vals[j]
                comp[i-1]=comp[j]
            t=bytes(vals[x&m]^vals[256+(x&r)] for x in _X)
            cells=[]
            if holes:
                col=bytes(int(comp[x&m]!=comp[256+(x&r)]) for x in _X)
                cells=[(col,{0:0})]
            opts.append((need*1.55+7+holes,t,'双表异或%02x'%m,need+12 if not holes else 100,cells))
            if len(opts)==3: break
    return opts

def _relations():
    # Recode an input as two ordered bit strings, compare in either bit order.
    cols=[]
    for m in range(1,128):
        if _W[m]!=4: continue
        for rev in range(2):
            left=[1<<i for i in range(8) if m>>i&1]
            right=[1<<i for i in range(8) if not m>>i&1]
            if rev: right.reverse()
            c=bytearray(256)
            for a,b in zip(left,right):
                for x in _X:
                    if bool(x&a)!=bool(x&b): c[x]=1 if x&a else 2
            cols.append((m,bytes(c)))
    return tuple(cols)
_REL=_relations()
def _compare(xs,seen):
    res=[]
    for m,col in _REL:
        r={}
        for x in xs:
            if r.setdefault(col[x],seen[x])!=seen[x]: break
        else:
            t=col.translate(bytes(r.get(i,0) for i in _X))
            res.append((12,t,'两组比较%02x'%m,24 if len(r)==3 else 100,[(col,r)] if len(r)<3 else []))
    return res

def _infer(seen,banks):
    xs=list(seen)
    n=len(xs)
    # Interleave probes to expose collisions early.
    xs=xs[::2]+xs[1::2]
    yy=[{x:(v>>j)&1 for x,v in seen.items()} for j in (0,1)]
    yy.append({x:yy[0][x]^yy[1][x] for x in xs})
    polys=[_poly(xs,[y[x] for x in xs]) for y in yy]
    sets=[_fit(xs,y,b,p) for y,b,p in zip(yy,banks,polys)]
    if polys[0] and polys[0][0]==1:
        mask=(polys[0][1]>>1)&255
        carry=bytes(((_W[x&mask]+(polys[0][1]&1))>>1)&1 for x in _X)
        res=_poly(xs,[yy[1][x]^carry[x] for x in xs])
        if res and res[0]<=1:
            sets[1].append((7.5,_xor(res[2],carry),'模4加法',19,()))
            sets[1].sort(key=lambda o:o[0])
    cand=_translate(xs,seen)
    peel=_peel(xs,seen)
    if peel: cand.append(peel)
    for i,j in ((0,1),(0,2),(1,2)):
        for a,b in [(sets[i][0],s) for s in sets[j][:4]]+[(s,sets[j][0]) for s in sets[i][1:4]]:
            low,high=a[1],b[1]
            if j==2:
                if i: low,high=_xor(low,high),low
                else: high=_xor(low,high)
            t=(int.from_bytes(low,'little')|(int.from_bytes(high,'little')<<1)).to_bytes(256,'little')
            cand.append((a[0]+b[0],t,a[2]+'+'+b[2],max(a[3],b[3]),[c for c in (a[4],b[4]) if c]))
    for k,m,col in _P:
        r={}
        for x in xs:
            if r.setdefault(col[x],seen[x])!=seen[x]: break
        else:
            holes=(1<<k)-len(r)
            t=col.translate(bytes(r.get(i,0) for i in _X))
            cand.append((5+k+1.55*(1<<k)+2*holes,t,'联合掩码%02x'%m,
                         (1<<k)+max(8,k+2) if not holes else 100,[(col,r)] if holes else []))
            break
    for p in range(3,33):
        r={}
        for x in xs:
            if r.setdefault(x%p,seen[x])!=seen[x]: break
        else:
            col=bytes(x%p for x in _X)
            t=col.translate(bytes(r.get(i,0) for i in _X))
            cand.append((7+p*1.65,t,'周期%d'%p,2*p+10 if len(r)==p else 100,[(col,r)] if len(r)<p else []))
            break
    sx=sorted(xs)
    boundaries=[(a,b) for a,b in zip(sx,sx[1:]) if seen[a]!=seen[b]]
    if len(boundaries)<=8:
        t=bytearray([seen[sx[0]]])*256
        for a,b in boundaries:
            pos=(a+b+1)//2
            t[pos:]=bytes([seen[b]])*(256-pos)
        cand.append((3+8*len(boundaries),bytes(t),'区间%d'%len(boundaries),
                     32 if all(b-a==1 for a,b in boundaries) else 100,[]))
    if len(set(seen.values()))>1:
        cand.extend(_compare(xs,seen))
        cand.extend(_ramps(seen))
        if n>=36 and min(o[0] for o in cand)>49:
            cand.extend(_factor(xs,seen))
    cand.sort(key=lambda o:o[0])
    return cand,boundaries

def _probe(seen,cand,bounds,count):
    best,t,_,_,_=cand[0]
    pool=[x for x in _ORDER if x not in seen]
    result=[]
    def add(x):
        if x not in seen and x not in result and len(result)<count: result.append(x)
    if len(bounds)<=5:
        for a,b in bounds:
            if b>a+1: add((a+b)//2)
        if 0<len(bounds)<=4 and best<40:
            for a,b in bounds:
                if b-a>=5:
                    add(a+(b-a)//4)
                    add(b-(b-a)//4)
    # For a small minority class, challenge the nearest untested edges.
    if 1<len(set(seen.values())) and len(seen)>=24:
        freq={v:list(seen.values()).count(v) for v in set(seen.values())}
        for x,v in seen.items():
            if freq[v]<=max(1,len(seen)//24):
                for m in (1,2,4,8,16,32,64,128):
                    if len(result)<count//2: add(x^m)
    diff=set()
    for score,alt,label,_,cells in cand:
        if score>best*1.32+6: break
        for col,r in cells:
            keys=set(r)
            for x in pool:
                if col[x] not in keys:
                    add(x)
                    keys.add(col[x])
                    if len(result)>=count: return result
        if alt!=t and alt not in diff:
            diff.add(alt)
            if not any(t[x]!=alt[x] for x in result):
                add(next(x for x in pool if t[x]!=alt[x]))
    # Fill unused slots with a deterministic dispersed ordering.
    for x in pool:
        if len(result)>=count: break
        add(x)
    return result

def learn(ask,emit):
    seen={}
    banks=[list(_S) for _ in range(3)]
    schedule=list(_START)
    prev=None
    while len(seen)<96:
        for x in schedule: seen[x]=ask(x)
        n=len(seen)
        cand,bounds=_infer(seen,banks)
        best,t,label,need,cells=cand[0]
        miss=sum(prev[x]!=seen[x] for x in schedule) if prev is not None else 0
        conflict=any(s<best+1.5 and u!=t for s,u,*_ in cand)
        if n in (24,48,96):
            use=n>=need and not conflict and len(set(t))>1 and (not miss or n>=48 or (best<=20 and len(set(t))>=3))
            if n<96 and miss and ('分支' in label or '掩码' in label and len(set(t))<4):
                use=False
            if min(t.count(v) for v in set(t))<4: use=False
            if len(set(t))==2:
                if min(t.count(v) for v in set(t))<=16: use=False
                if any(all(t[x]==t[x&m] for x in _X) for m in (1,2,4,8,16,32,64,128)): use=False
            if '分支' in label and miss: use=False
            if n==48 and miss and ('掩码' in label or '计数' in label) and not label.startswith('联合掩码'):
                use=False
            if label.startswith('区间') and (len(set(t))<4 or miss): use=False
            emit(t,use,f'{label}。上轮盲测错 {miss}/{len(schedule)}，'+
                 ('有近似等价异议。' if conflict else '当前符合全部读数。')+
                 ('新反例即撤回。' if use else '证据不足，暂缓。'))
        if n==96: return
        prev=t
        schedule=_probe(seen,cand,bounds,{16:4,20:4,24:12,36:12,48:24,72:24}[n])
