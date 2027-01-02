"""Counterexample-tested coordinate models for a finite black box."""
from itertools import product
from random import Random
from heapq import heappop, heappush
from operator import itemgetter

R=range(7)
I=range(6)
A=range(5)

def design():
    # This permutation family passes the no-affine-alias test in experiments.py.
    g=Random(17)
    p=[g.sample(R,7) for i in I]
    rows=[tuple(p[i][(x+i*y)%7] for i in I) for x in R for y in R]
    g.shuffle(rows)
    return rows

def linear(xs,ys):
    # Solve all output columns in the same elimination.
    m=[list(s)+[1]+list(t) for s,t in zip(xs,ys)]
    k=0
    for j in R:
        h=next((h for h in range(k,len(m)) if m[h][j]),None)
        if h is None: return None
        m[k],m[h]=m[h],m[k]
        q=pow(m[k][j],-1,7)
        v=m[k]=[(c*q)%7 for c in m[k]]
        for h,u in enumerate(m):
            if h!=k and (b:=u[j]):
                m[h]=[(c-b*d)%7 for c,d in zip(u,v)]
        k+=1
        if k==7: break
    return list(zip(*[row[7:] for row in m[:7]]))

def val(f,x):
    tag=f[0]
    if tag=='lin':return (f[2]+sum(x[i]*c for i,c in f[1]))%7
    if tag=='gate':
        j,c,b=f[2][x[f[1]]]
        return (x[j]*c+b)%7
    if tag=='tab':return (f[3][7*x[f[1]]+x[f[2]]]+(x[f[4]] if f[4]!=-1 else 0))%7
    if tag=='poly':return (f[2]+sum(x[i]*c if j==-1 else x[i]*x[j]*c for i,j,c in f[1]))%7
    if tag=='one':return f[2][x[f[1]]]
    return x[f[1]]

def deps(f):
    if f[0]=='lin':return {j for j,c in f[1]}
    if f[0]=='gate':return {f[1]}|{j for j,c,b in f[2] if c}
    if f[0]=='tab':return set(f[1:3])|({f[4]} if f[4]!=-1 else set())
    if f[0]=='poly':return {k for i,j,c in f[1] for k in (i,j) if k>=0}
    return {f[1]}

def fit(xs,ys):
    coeff=linear(xs[:12],ys[:12]) or linear(xs,ys)
    out=[];witness=[]
    for d,y in enumerate(zip(*ys)):
        if coeff:
            f=('lin',tuple((j,c) for j,c in enumerate(coeff[d][:6]) if c),coeff[d][6])
            bad=next((i for i,x in enumerate(xs) if val(f,x)!=y[i]),None)
            if bad is None:
                out.append(f);continue
            witness.append((d,f,xs[bad],val(f,xs[bad]),y[bad]))
        out.append(nonlin(xs,y,d))
    return tuple(out),witness

def nonlin(xs,y,d):
    candidates=[]
    for i in I:
        bins=[[] for v in R]
        for s,t in zip(xs,y): bins[s[i]].append((s,t))
        if all(len(set(t for s,t in row))==1 for row in bins):
            return ('one',i,tuple(row[0][1] for row in bins))
        parts=[]
        for row in bins:
            (u,h),(v,k)=row[:2]
            for j in I:
                if i==j:continue
                c=(k-h)*pow((v[j]-u[j])%7,-1,7)%7
                b=(h-c*u[j])%7
                if all((s[j]*c+b)%7==t for s,t in row):
                    parts.append((j if c else 0,c,b));break
            else:break
        if len(parts)==7:
            candidates.append((len(set(parts)),('gate',i,tuple(parts))))
    if candidates:return min(candidates)[1]
    return ('unknown',d)

def extra_models(xs,ys,m):
    # An arbitrary two-coordinate table interpolates ALL 49 rows. Use
    # independent observations to contest its support and residual frame.
    out=list(m)
    for d,f in enumerate(m):
        if f[0]!='unknown':continue
        candidates=[]
        for base in [-1]+list(I):
            y=[(t[d]-(x[base] if base>=0 else 0))%7 for x,t in zip(xs,ys)]
            for i in I:
                for j in range(i):
                    if base in (i,j):continue
                    arr=[0]*49
                    for k in range(49):
                        x=xs[k];arr[x[i]*7+x[j]]=y[k]
                    if all(arr[x[0][i]*7+x[0][j]]==x[1] for x in zip(xs[49:],y[49:])):
                        candidates.append(('tab',i,j,tuple(arr),base))
        if len(candidates)==1:out[d]=candidates[0]
    return tuple(out)

def quadratic(xs,ys,m):
    # Solve for the whole degree-two feature space, if identified.
    terms=[(i,-1) for i in I]+[(i,j) for i in I for j in range(i+1)]
    def features(x):return [1]+list(x)+[x[i]*x[j]%7 for i,j in terms[6:]]
    # Incremental basis. Each basis row ends with six observations.
    basis={}
    for x,y in zip(xs,ys):
        row=features(x)+list(y)
        for k in range(28):
            if not (b:=row[k]):continue
            if k in basis:
                row=[(c-b*d)%7 for c,d in zip(row,basis[k])]
            else:
                q=pow(b,-1,7)
                basis[k]=[c*q%7 for c in row];break
        if len(basis)==28:break
    if len(basis)<28:return m
    out=list(m)
    for d,f in enumerate(m):
        if f[0]!='unknown':continue
        z=[0]*28
        for i in reversed(range(28)):
            v=basis[i];z[i]=(v[28+d]-sum(v[j]*z[j] for j in range(i+1,28)))%7
        poly=('poly',tuple((i,j,c) for (i,j),c in zip(terms,z[1:]) if c),z[0])
        if all(val(poly,x)==y[d] for x,y in zip(xs,ys)):out[d]=poly
    return tuple(out)

def discover(probe,limit):
    if limit<255:return None
    xs=design();models=[];ev=[]
    for a in A:
        ys=[probe(s,a) for s in xs]
        m,b=fit(xs,ys)
        if any(f[0]=='unknown' for f in m):m=quadratic(xs,ys,m)
        # Challenge a confident prediction by changing every coordinate
        # it considers irrelevant. Also test an independent off-grid point.
        rng=Random(871+a)
        tests=[tuple(rng.randrange(7) for _ in I)]
        d=min(I,key=lambda j:(m[j][0]=='unknown',m[j]==('lin',((j,1),),0),len(deps(m[j]))))
        scope=deps(m[d]);u=xs[0]
        tests.append(tuple(u[i] if i in scope and len(scope)<6 else
                           (u[i]+rng.randrange(1,7))%7 for i in I))
        vs=[probe(x,a) for x in tests]
        fails=[(j,m[j],x,val(m[j],x),t[j]) for x,t in zip(tests,vs)
               for j in I if m[j][0]!='unknown' and val(m[j],x)!=t[j]]
        if fails:
            m,_=fit(xs+tests,ys+vs)
            if any(f[0]=='unknown' for f in m):m=quadratic(xs+tests,ys+vs,m)
        models.append(m)
        ev.append((tests[-1],vs[-1],fails+b,(ys+vs,tests) if any(f[0]=='unknown' for f in m) else None,
                   (d,u,ys[0][d],sorted(scope))))
    return (tuple(models),ev)

def explain(memory):
    if not memory:return 'No prior model'
    models,ev=memory
    a=max(A,key=lambda j:len(ev[j][2]))
    s,t,b,raw,challenge=ev[a]
    return ('49 pair-covering probes/action + 2 challenges. Anchor (column,input,value,proposed scope) %s. Action %d: %s -> %s. '
            'First rejected column (output, hypothesis, input, prediction, observation): %s. '
            'Retained columns: %s. Dependency sets %s determine local reverse tables; '
            'invertible linear maps admit direct reverse search. Unknowns require real probes.'%
            (challenge,a,s,t,b[:1],models[a],[sorted(deps(f)) for f in models[a]]))[:3000]

def inverse(m):
    if any(f[0]!='lin' for f in m):return
    rows=[[dict(f[1]).get(i,0) for i in I]+[-f[2]]+[int(i==j) for i in I] for j,f in enumerate(m)]
    for i in I:
        h=next((h for h in range(i,6) if rows[h][i]),None)
        if h is None:return
        rows[i],rows[h]=rows[h],rows[i]
        q=pow(rows[i][i],-1,7)
        v=rows[i]=[c*q%7 for c in rows[i]]
        for h,u in enumerate(rows):
            if h!=i and (b:=u[i]):rows[h]=[(c-b*d)%7 for c,d in zip(u,v)]
    return tuple(('lin',tuple((j,c) for j,c in enumerate(row[7:]) if c),row[6]) for row in rows)

def original_compile(m):
    changed=[i for i in I if m[i]!=('lin',((i,1),),0)]
    block=sorted(set(changed).union(*(deps(m[i]) for i in changed)))
    if len(block)<=3 and block:
        read=itemgetter(*block)
        fw={};rv={}
        for v in product(R,repeat=len(block)):
            x=[0]*6
            for i,k in zip(block,v):x[i]=k
            y=tuple(val(m[i],x) for i in block)
            key=read(x)
            fw[key]=y
            rv.setdefault(y[0] if len(block)==1 else y,[]).append(v)
        def step(s):
            t=list(s)
            for i,k in zip(block,fw[read(s)]):t[i]=k
            return tuple(t)
        def back(s):
            p=[]
            for v in rv.get(read(s),()):
                t=list(s)
                for i,k in zip(block,v):t[i]=k
                p.append(tuple(t))
            return p
        return step,back
    def build(fs):
        if all(f[0]=='lin' and len(f[1])==1 for f in fs):
            rows=[(f[1][0][0],tuple((x*f[1][0][1]+f[2])%7 for x in R)) for f in fs]
            return lambda s:tuple(t[s[j]] for j,t in rows)
        return lambda s:tuple(val(f,s) for f in fs)
    if all(f[0]=='one' or (f[0]=='lin' and len(f[1])==1) for f in m):
        cols=[next(iter(deps(f))) for f in m]
        tabs=[tuple(val(f,(k,)*6) for k in R) for f in m]
        if len(set(cols))==6 and all(len(set(row))==7 for row in tabs):
            fc=list(zip(cols,tabs))
            bc=[(cols.index(i),tuple(tabs[cols.index(i)].index(k) for k in R)) for i in I]
            return (lambda s:tuple(t[s[j]] for j,t in fc),
                    lambda s:(tuple(t[s[j]] for j,t in bc),))
    inv=inverse(m)
    if inv:
        rev=build(inv)
        return build(m),lambda s:(rev(s),)
    return build(m),None

def search(ops,start,goal):
    F={start:()};B={goal:()}
    p=[start];q=[goal]
    can=all(b for f,b in ops)
    fuel=9000 if not can or any(getattr(b,"new",False) for f,b in ops) else 19000
    for depth in range(16):
        nxt=[]
        if can and len(q)<len(p):
            for s in q:
                for a,(_,rev) in enumerate(ops):
                    for t in rev(s):
                        if t in B:continue
                        if t in F:return F[t]+(a,)+B[s]
                        B[t]=(a,)+B[s];nxt.append(t)
                fuel-=5
                if fuel<=0:return
            q=nxt
        else:
            for s in p:
                for a,(fw,_) in enumerate(ops):
                    t=fw(s)
                    if t in F:continue
                    if t in B:return F[s]+(a,)+B[t]
                    F[t]=F[s]+(a,);nxt.append(t)
                fuel-=5
                if fuel<=0:return
            p=nxt
        if not nxt:break

def solve(memory,probe,start,goal,limit):
    if start==goal:return []
    if memory is None and limit>=255:
        memory=discover(probe,255);limit-=255
    cache={}
    def ask(s,a):
        nonlocal limit
        if (s,a) not in cache:
            if limit<=0:return
            cache[s,a]=probe(s,a);limit-=1
        return cache[s,a]
    models=list(memory[0]) if memory else [None]*5
    if memory:
        rng=Random(801)
        for a,(_,_,_,raw,_) in enumerate(memory[1]):
            if raw and limit>=12:
                tests=[start,goal]+[tuple(rng.randrange(7) for i in I) for _ in range(10)]
                ys=raw[0]+[ask(s,a) for s in tests]
                models[a]=extra_models(design()+raw[1]+tests,ys,models[a])
    ops=[compile_model(m) if m and all(f[0]!='unknown' for f in m) else None for m in models]
    if all(ops):
        path=search(ops,start,goal)
        if path:
            s=start
            for a in path:
                s=ask(s,a)
                if s is None:return
            if s==goal:return list(path)
    # Mix exact simulated edges and observed edges when only some
    # actions are understood. Verify even the local shortcuts.
    heap=[(0,0,start,())];best={start:0}
    fuel=2600
    while limit and heap and fuel:
        _,g,s,p=heappop(heap)
        if g!=best[s] or g>=16:continue
        fuel-=1
        for a in A:
            t=ops[a][0](s) if ops[a] and not all(ops) else ask(s,a)
            if t is None:return
            if t==goal:
                path=p+(a,);x=start
                for j in path:
                    x=ask(x,j)
                    if x is None:return
                if x==goal:return list(path)
            if g+1<best.get(t,17):
                best[t]=g+1
                h=sum(u!=v for u,v in zip(t,goal))
                heappush(heap,(g+1+2*h,g+1,t,p+(a,)))

"""Synthesize a reverse program from dependencies. No world-specific paths or tables."""
def synthesize(m):
    # A block outputs several columns. Forget all variable names and ask
    # which equations can be executed as decoders given values we already know.
    graph=[deps(f) for f in m]
    known=set();instructions=[]
    while len(known)<len(I):
        candidates=[]
        for j,scope in enumerate(graph):
            if len(scope-known)!=1 or len(scope)>3:continue
            i,=scope-known
            context=tuple(sorted(scope-{i}))
            table=[];row=[0]*6
            for v in product(R,repeat=len(context)):
                for k,c in zip(context,v):row[k]=c
                inv=[-1]*7
                for a in R:
                    row[i]=a;v0=val(m[j],row)
                    if inv[v0]!=-1:break
                    inv[v0]=a
                if -1 in inv:break
                table.extend(inv)
            else:
                candidates.append((len(table),i,j,context,bytes(table)))
        if not candidates:return
        _,i,j,context,table=min(candidates)
        instructions.append((i,j,context,table));known.add(i)
    return tuple(instructions)

def reverse_program(instructions):
    def back(t):
        s=[0]*6
        for i,j,context,table in instructions:
            at=0
            for k in context:at=at*7+s[k]
            s[i]=table[at*7+t[j]]
        return (tuple(s),)
    back.new=True
    return back

def early(m):
    fw,back=original_compile(m)
    if back:return fw,back
    program=synthesize(m)
    if program:return fw,reverse_program(program)
    return fw,None

"""Use a sequential program of delayed single-input constraints if a local table is too large."""
def delay(m):
    scopes=list(map(deps,m));known=set();steps=[]
    while len(known)<6:
        options=[]
        for j,s in enumerate(scopes):
            if len(s-known)!=1:continue
            i,=s-known
            f=m[j]
            # An additive occurrence can be isolated by subtracting the
            # contribution at zero. More complex occurrences get all seven trials.
            c=None
            if f[0]=='lin':c=dict(f[1]).get(i)
            if f[0]=='poly' and all(i not in (a,b) for a,b,w in f[1] if b!=-1):
                c=next((w for a,b,w in f[1] if a==i and b==-1),None)
            if f[0]=='tab' and f[4]==i:c=1
            options.append((not c,len(s),j,i,pow(c,-1,7) if c else 0))
        if not options:return
        _,_,j,i,factor=min(options);steps.append((j,i,factor));known.add(i)
    return steps

def delayed(m,steps):
    def back(t):
        frontier=[[0]*6]
        for j,i,factor in steps:
            f=m[j]
            if factor:
                for s in frontier:s[i]=(t[j]-val(f,s))*factor%7
                continue
            active=[]
            for s in frontier:
                for digit in R:
                    s[i]=digit
                    if val(f,s)==t[j]:active.append(s.copy())
            if not active or len(active)>32:return ()
            frontier=active
        return tuple(map(tuple,frontier))
    back.new=True
    return back

def compile_model(m):
    fw,back=early(m)
    if back:return fw,back
    steps=delay(m)
    return (fw,delayed(m,steps)) if steps else (fw,None)
