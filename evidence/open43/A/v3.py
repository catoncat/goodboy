"""Local falsification of partitions and algebraic completions of the cube."""
R=range(256)
FULL=(1<<256)-1
B=tuple(1<<x for x in R)
W=tuple(1<<j for j in range(8))
M=sorted(R,key=int.bit_count)
def _partition(keys):
    d={}
    for x,key in enumerate(keys):
        d[key]=d.get(key,0)|B[x]
    return tuple(sorted(d.values(),key=int.bit_count,reverse=True))
PROJ=tuple((m,_partition(x&m for x in R)) for m in M)
COL=tuple(sum(B[x] for x in R if x&m==m) for m in M[:93])
WEIGHT=tuple((m,a,_partition(((x^a)&m).bit_count() for x in R))
             for m in M if m.bit_count()>=3 for a in range((m+1)//2) if a&m==a)
PER=tuple((p,_partition(x%p for x in R)) for p in range(3,42) if p&(p-1))
FIRST=(0,255,201,39,30,240,106,85,172,147,57,198,118,143,97,152,76,162,91,149,229,52,171,82,11,250,125,71,182,165,212,177,142,29,116,226,232,202,23,86)
ORDER=tuple(dict.fromkeys(FIRST+tuple((149*j+37)%256 for j in R)))
def _fit(groups,s,a,b):
    x=y=0; missing=[]
    for g in groups:
        h=g&s
        if not h:
            missing.append(g)
            continue
        if h&a:
            if h&~a:return None
            x|=g
        if h&b:
            if h&~b:return None
            y|=g
    return x,y,missing
def _wire(s,a,b,limit=8):
    best=None
    for m,groups in PROJ:
        if m.bit_count()>limit:break
        fit=_fit(groups,s,a,b)
        if fit:
            if best is None or len(fit[2])<len(best[3]):
                limit=m.bit_count()
                best=(m,*fit)
                if not fit[2]: break
    return best
def _eliminate(s,targets,n):
    base=[None]*256
    out=[None]*len(targets)
    for i,v in enumerate(COL):
        if i==9 and n<37:break
        if i==37 and n<93:break
        u=v&s
        while u:
            k=u.bit_length()-1
            t=base[k]
            if t is None:
                base[k]=(u,v)
                break
            u^=t[0];v^=t[1]
        if i in (8,36,92):
            for j,u in enumerate(targets):
                if out[j] is not None:continue
                v=0
                while u:
                    t=base[u.bit_length()-1]
                    if t is None:break
                    u^=t[0];v^=t[1]
                if not u:out[j]=(i+1,v)
    return out
def _translate(x,d):
    while d:
        w=d&-d
        mask=COL[w.bit_length()]
        x=((x&mask)>>w)|((x&~mask)<<w)
        d-=w
    return x

def _quotient(s,a,b,seen):
    # Every conflicting pair forbids an entire translation, not just two points.
    colors=(s&~a&~b,s&a&~b,s&~a&b,s&a&b)
    valid=FULL
    for x,y in seen.items():
        valid&=~_translate(s^colors[y],x)
    if valid.bit_count()<8:return
    beam=[(1,valid)]
    best=1
    for dim in range(1,8):
        trial={}
        for space,candidates in beam:
            rest=candidates^space
            while rest:
                d=(rest&-rest).bit_length()-1
                coset=_translate(space,d)
                rest&=~coset
                new=space|coset
                if new not in trial:
                    trial[new]=candidates&_translate(candidates,d)
        if not trial:break
        beam=sorted(trial.items(),key=lambda t:t[1].bit_count(),reverse=True)[:5]
        best=beam[0][0]
    if best.bit_count()<8:return
    groups=[]; rest=FULL
    while rest:
        g=_translate(best,(rest&-rest).bit_length()-1)
        groups.append(g);rest^=g
    k=len(groups).bit_length()-1
    return 2*len(groups)+k*(8-k)+2,"translation rank %d"%k,*_fit(groups,s,a,b)

CUBES=tuple((m,g) for m,gs in PROJ if 1<=m.bit_count()<=4 for g in gs)
def _peel(s,a,b):
    colors=(s&~a&~b,s&a&~b,s&~a&b,s&a&b)
    x=y=cost=0; rest=FULL
    for step in range(6):
        active=[i for i,t in enumerate(colors) if t&rest]
        if len(active)==1:
            label=active[0]
            if label&1:x|=rest
            if label&2:y|=rest
            return cost+4,"ordered cubes %d"%step,x,y,()
        top=0;rule=None
        for m,g in CUBES:
            size=m.bit_count()
            h=s&rest&g
            count=h.bit_count()
            if count<3 or count*10<=top*size:continue
            for i in active:
                if not h&~colors[i]:
                    top=count*10/size
                    rule=g,i,size
                    break
        if not rule:break
        g,i,size=rule
        if i&1:x|=rest&g
        if i&2:y|=rest&g
        rest&=~g
        cost+=4+size*4

def _exception(s,a,b,seen):
    # Minimal axis-aligned face enclosing all sightings of the minority.
    vals=list(seen.values())
    if len(set(vals))!=2:return
    main=max(range(4),key=vals.count)
    ones=[x for x in seen if seen[x]!=main]
    if len(ones)>len(seen)//4:return
    ref=ones[0];mask=255
    for x in ones:mask&=~(ref^x)
    if any((x^ref)&mask==0 and seen[x]==main for x in seen):return
    face=FULL
    for w in W:
        if w&mask:
            col=COL[w.bit_length()]
            face&=col if ref&w else ~col
    def plane(bit):
        return (face if seen[ref]&bit else 0)|((FULL^face) if main&bit else 0)
    gaps=[B[ref^w] for w in W if w&mask and ref^w not in seen]
    return 9+mask.bit_count(),"exception face %02x"%mask,plane(1),plane(2),gaps

def _complete(s,a,b,seen,weights):
    n=len(seen); choices=[]
    def add(cost,desc,x,y,missing=(),safe=True):
        choices.append((cost,desc,x,y,missing,safe))
    m,x,y,missing=_wire(s,a,b)
    size=1<<m.bit_count()
    pcost=2*size+(7 if m else 1)
    add(pcost,"wires %02x"%m,x,y,missing,m!=0)
    if not m:return choices[0],weights
    z=a^b
    targets=[a,b,z]
    solved=_eliminate(s,targets,n)
    for i,j in ((0,1),(1,2),(0,2)):
        if not solved[i] or not solved[j]:continue
        da,u=solved[i]; db,v=solved[j]
        add(da+db,"GF2 %d+%d"%(da,db),u^v if i==1 else u,u^v if i==0 and j==2 else v if j==1 else u if i==1 else v,(),max(da,db)+6<=n)
    if solved[0] and solved[0][0]==9:
        lo=solved[0][1]
        carry=t=0
        for w in (0,)+W:
            if (lo>>w&1)^(w!=0 and lo&1):
                term=FULL if w==0 else COL[w.bit_length()]
                carry^=term&t;t^=term
        hi=_eliminate(s,[b^(s&carry)],9)[0]
        if hi:add(19,"sum mod 4",lo,hi[1]^carry)
    new=[]
    if pcost>12:
        for m1,center,groups in weights:
            fit=_fit(groups,s,a,b)
            if fit is None:continue
            new.append((m1,center,groups))
            add(2*len(groups)+(8 if m1==255 else 13),"weight %02x/%02x"%(m1,center),*fit)
        for p,groups in PER:
            if 2*p+6>=pcost:break
            fit=_fit(groups,s,a,b)
            if fit:add(2*p+6,"period %d"%p,*fit)
    else:new=weights
    if pcost>15:
        partial=[]
        for i,t in enumerate(targets):
            row=[]
            if solved[i]:
                d,v=solved[i]
                row.append((d,"xor%d"%d,v,[]))
            q=_wire(s,t,0,6)
            if q:
                r,v,_,holes=q
                row.append(((1<<r.bit_count())+(7 if r else 0),"bits%02x"%r,v,holes))
            if not row:partial.append(None)
            else:partial.append(min(row,key=lambda el:el[0]))
        for i,j in ((0,1),(1,2),(0,2)):
            if not partial[i] or not partial[j]:continue
            ca,na,u,ha=partial[i];cb,nb,v,hb=partial[j]
            add(ca+cb+3,na+"+"+nb,u^v if i==1 else u,u if i==1 else u^v if j==2 else v,ha+hb,max(ca,cb)+6<=n)
    if pcost>25 and n>=24 and min(c[0] for c in choices)>20:
        quotient=_quotient(s,a,b,seen)
        if quotient:add(*quotient)
    if pcost>30 and n>=24:
        rules=_peel(s,a,b)
        if rules:add(*rules,safe=n>=60)
    face=_exception(s,a,b,seen)
    if face:add(*face,safe=n>=40)
    seq=sorted(seen)
    changes=[(u,v) for u,v in zip(seq,seq[1:]) if seen[u]!=seen[v]]
    if len(changes)<=min(9,n//5):
        x=y=0;gaps=[]
        for i,u in enumerate(seq):
            v=seq[i+1] if i+1<n else 256
            if v<256 and seen[v]!=seen[u] and v-u>1:
                gaps.append(B[(u+v)//2])
                v=(v+u+1)//2
            g=B[v]-B[u] if v<256 else (1<<256)-B[u]
            if seen[u]&1:x|=g
            if seen[u]&2:y|=g
            if i and seen[u]!=seen[seq[i-1]]:
                g=B[u]-B[(seq[i-1]+u+1)//2]
                if seen[u]&1:x|=g
                if seen[u]&2:y|=g
        add(6+6*len(changes),"integer runs",x,y,gaps)
    if n>=32 and min(c[0] for c in choices)>25:
        for w in W:
            left=s&~COL[w.bit_length()];right=s^left
            if min(left.bit_count(),right.bit_count())<10:continue
            both=[]
            for part in (left,right):
                q=_wire(part,a&part,b&part,4)
                candidates=[]
                if q:
                    r,u,v,holes=q
                    candidates.append((2*(1<<r.bit_count())+(6 if r else 0),u,v,holes,"w%02x"%r))
                aa,bb=_eliminate(part,[a&part,b&part],9)
                if aa and bb:candidates.append((18,aa[1],bb[1],[],"xor"))
                if not candidates:break
                both.append(min(candidates,key=lambda t:t[0]))
            if len(both)==2:
                (c,u,v,h,na),(d,l,r,j,nb)=both
                g=COL[w.bit_length()]
                holes=[z&~g for z in h if z&~g]+[z&g for z in j if z&g]
                add(5+c+d,"split %02x %s/%s"%(w,na,nb),(u&~g)|(l&g),(v&~g)|(r&g),holes,n>=44)
    choices.sort(key=lambda c:(c[0],len(c[4])))
    cost,desc,x,y,missing,safe=choices[0]
    for c,d,u,v,h,_ in choices[1:]:
        if c>cost+3:break
        diff=((x^u)|(y^v))&~s
        if diff and not h:
            safe=False
            missing=list(missing)+[diff]
            break
    return (cost,desc,x,y,missing,safe),new
def learn(ask,emit):
    seen={};s=a=b=0
    weights=WEIGHT
    todo=[];prev=None
    for end in (20,24,32,40,48,60,72,84,96):
        wrong=0
        queue=iter(dict.fromkeys(todo+list(ORDER)))
        while len(seen)<end:
            x=next(queue)
            if prev is not None and name=="integer runs":
                seq=sorted(seen)
                gap,l=max(((r-l,l) for l,r in zip(seq,seq[1:]) if seen[l]!=seen[r]),default=(0,0))
                if gap>1:x=l+gap//2
            if x in seen:continue
            y=ask(x); seen[x]=y
            s|=B[x]
            if y&1:a|=B[x]
            if y&2:b|=B[x]
            if prev is not None and prev[x]!=y:wrong+=1
            if len(seen)==end:break
        (cost,name,u,v,holes,safe),weights=_complete(s,a,b,seen,weights)
        todo=[]
        for group in holes:
            group&=~s
            if group:todo.append((group&-group).bit_length()-1)
        if holes and name.startswith("wires"):
            mask=int(name[-2:],16)
            active=[i for i in W if i&mask]
            for group in holes:
                pt=(group&-group).bit_length()-1
                for w in active:
                    if pt^w in seen:
                        if seen[pt^w]&1:u|=group&~s
                        if seen[pt^w]&2:v|=group&~s
                        break
        prev=bytes(((u>>i)&1)+2*((v>>i)&1) for i in R)
        if end in (24,48,96):
            minority=end-max(list(seen.values()).count(i) for i in range(4))
            use=bool(safe and not holes and minority>=4 and cost+8<=2*end and (end>=60 or wrong==0 or (name.startswith("wires") and end>=40)))
            emit(prev,use,"%s; %d open classes; %d misses since previous fit. A mismatching probe rejects this table."%(name,len(holes),wrong))
