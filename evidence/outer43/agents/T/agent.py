"""Balanced interventions, local laws and enumerable preimages."""
import random
from itertools import product

D=range(6)
A=range(5)
V=range(7)
pairs=[(i,j) for i in D for j in range(i,6)]

def design():
    r=random.Random(17)
    levels=[r.sample(list(V),7) for i in D]
    xs=[tuple(levels[i][(u+i*v)%7] for i in D) for u,v in product(V,repeat=2)]
    r.shuffle(xs)
    return xs+[tuple(r.randrange(7) for i in D) for _ in range(2)]

def features(x,quad):
    return [1,*x]+([x[i]*x[j]%7 for i,j in pairs] if quad else [])

def reduce_rows(rows,n):
    rows=[list(x) for x in rows]
    for i in range(n):
        k=next((j for j in range(i,len(rows)) if rows[j][i]),None)
        if k is None:return
        rows[i],rows[k]=rows[k],rows[i]
        p=pow(rows[i][i],-1,7)
        h=rows[i]=[a*p%7 for a in rows[i]]
        for j,b in enumerate(rows):
            if j!=i and b[i]:
                q=b[i]
                rows[j]=[(a-q*c)%7 for a,c in zip(b,h)]
    return rows[:n]

def fit(xs,ys,quad):
    n=28 if quad else 7
    if len(xs)<n+2:return
    rows=reduce_rows([features(x,quad)+list(y) for x,y in zip(xs[:n+4],ys)],n)
    if rows:
        return [tuple(row[n+i] for row in rows) for i in D]

def poly(c):
    terms=[(i,k) for i,k in enumerate(c) if k]
    deps=set()
    for i,k in terms:
        if i:
            deps.update([i-1] if i<=6 else pairs[i-7])
    return ('p',tuple(sorted(deps)),tuple(terms))

def val(r,x):
    kind,_,args=r
    if kind=='p':
        n=0
        for i,c in args:
            if not i:n+=c
            elif i<=6:n+=x[i-1]*c
            else:
                j,k=pairs[i-7];n+=x[j]*x[k]*c
        return n%7
    if kind=='u':return args[x[r[1][0]]]
    if kind=='g':
        j,branches=args
        i,c,b=branches[x[j]]
        return (x[i]*c+b)%7
    if kind=='d':return (x[args[0]]+val(args[1],x))%7
    j,k,tab=args
    return tab[x[j]*7+x[k]]

def valid(rule,xs,y):
    return all(val(rule,x)==v for x,v in zip(xs,y))

def fibre(xs,y):
    if len(xs)<49:return None
    best=None;score=100
    for j in D:
        groups=[[] for _ in V]
        for x,v in zip(xs,y):groups[x[j]].append((x,v))
        branches=[]
        for g in groups:
            x0,b=g[0]
            if all(t==b for x,t in g):
                branches.append((j,0,b));continue
            found=None
            for i in D:
                if i==j:continue
                x1,t=g[1]
                c=(t-b)*pow(x1[i]-x0[i],-1,7)%7
                d=(b-c*x0[i])%7
                if all((x[i]*c+d)%7==t for x,t in g):
                    found=(i,c,d);break
            if found is None:break
            branches.append(found)
        if len(branches)==7:
            dep=tuple(sorted({j}|{i for i,c,d in branches if c}))
            cost=len(set(branches))+len(dep)
            if cost<score:
                score=cost;best=('g',dep,(j,tuple(branches)))
    return best

def identify(xs,ys):
    cols=list(zip(*ys));rules=[None]*6
    for i,y in enumerate(cols):
        for j in D:
            t=[None]*7
            for x,v in zip(xs,y):
                if t[x[j]] not in (None,v):break
                t[x[j]]=v
            else:
                if None not in t:
                    rules[i]=('u',(j,),tuple(t));break
    for quad in (False,True):
        if all(rules):break
        cs=fit(xs,ys,quad)
        if cs:
            for i,c in enumerate(cs):
                if rules[i] is None:
                    r=poly(c)
                    if valid(r,xs,cols[i]):rules[i]=r
        if not quad:
            for i,y in enumerate(cols):
                if rules[i] is None:rules[i]=fibre(xs,y)
    ambiguities={}
    for i,y in enumerate(cols):
        if rules[i]:continue
        options=[]
        for j in D:
            for k in range(j+1,6):
                t=[0]*49
                for x,v in zip(xs[:49],y):t[7*x[j]+x[k]]=v
                r=('t',(j,k),(j,k,tuple(t)))
                if valid(r,xs[49:],y[49:]):options.append(r)
        # A stationary interaction can be simpler in displacement coordinates.
        delta=[(v-x[i])%7 for x,v in zip(xs,y)]
        for j in D:
            for k in range(j+1,6):
                if i in (j,k):continue
                t=[0]*49
                for x,v in zip(xs[:49],delta):t[7*x[j]+x[k]]=v
                r=('t',(j,k),(j,k,tuple(t)))
                if valid(r,xs[49:],delta[49:]):
                    options.append(('d',tuple(sorted((i,j,k))),(i,r)))
        if options:
            rules[i]=options[0];ambiguities[i]=options
    return rules,ambiguities

def affine_inv(rules):
    rows=[]
    for i,r in enumerate(rules):
        if r[0]=='u':
            t=r[2];c=(t[1]-t[0])%7
            if any((v*c+t[0])%7!=t[v] for v in V):return
            b=[t[0]]+[c if j==r[1][0] else 0 for j in D]
        elif r[0]=='p' and all(j<=6 for j,c in r[2]):
            b=[dict(r[2]).get(j,0) for j in range(7)]
        else:return
        rows.append(b[1:]+[(-b[0])%7]+[int(i==j) for j in D])
    m=reduce_rows(rows,6)
    if m:return [poly(row[6:]) for row in m]

def build(rules):
    if not all(rules):return ('unknown',rules)
    moved=[i for i,r in enumerate(rules) if r!=('u',(i,),tuple(V))]
    scope=sorted(set(moved).union(*(rules[i][1] for i in moved)))
    if len(scope)<=3:
        forward={};back={}
        for key in product(V,repeat=len(scope)):
            x=[0]*6
            for i,v in zip(scope,key):x[i]=v
            out=tuple(val(rules[i],x) for i in scope)
            forward[key]=out;back.setdefault(out,[]).append(key)
        return ('table',scope,forward,back)
    if all(r[0]=='u' for r in rules) and len({r[1] for r in rules})==6 and all(len(set(r[2]))==7 for r in rules):
        inv=[None]*6
        for i,(_,d,t) in enumerate(rules):inv[d[0]]=('u',(i,),tuple(t.index(v) for v in V))
    else:inv=affine_inv(rules)
    return ('formula',rules,inv)

def discover(probe,limit):
    if limit<255:return None
    xs=design();models=[];logs=[];alts=[];laws=[]
    for a in A:
        ys=[probe(x,a) for x in xs]
        rules,amb=identify(xs,ys)
        laws.append(rules);alts.append(amb)
        models.append(build(rules))
        for i,r in enumerate(rules):
            if r==('u',(i,),tuple(V)):continue
            d=(ys[0][i]-xs[0][i])%7
            fail=next((k for k in range(1,len(xs)) if (ys[k][i]-xs[k][i])%7!=d),None)
            logs.append((bool(fail),a,i,xs[0],ys[0],d,(xs[fail],ys[fail]) if fail else None,r))
    data=models,laws,alts,logs
    import pickle
    if len(pickle.dumps(data))>125000:
        return [('unknown',r) if a else m for m,r,a in zip(models,laws,alts)],laws,[{} for _ in A],logs
    return data

def explain(memory):
    if not memory:return 'Insufficient probes to complete design.'
    ms,laws,alts,logs=memory
    l=max(logs,key=lambda z:(z[0],z[-1] is not None and z[-1][0]=='g')) if logs else None
    return ('49 balanced inputs + 2 off-grid tests per action. Trial (refuted,action,output,x,y,proposed self offset,counterexample,selected law)='+str(l)+
            '. u=unary, p=polynomial, g=guard with (source,slope,offset) by level, t=pair table, d=displacement table. Search uses complete local preimages or inverted formulas when available, checks proposed paths. '+
            str([(m[0],[r[0] if r else '?' for r in laws[a]],{i:len(v) for i,v in alts[a].items()}) for a,m in enumerate(ms)]))[:2950]

def sub(x,scope,key):
    u=list(x)
    for i,v in zip(scope,key):u[i]=v
    return tuple(u)

def step(m,x):
    if m[0]=='table':
        _,s,f,_=m
        return sub(x,s,f[tuple(x[i] for i in s)])
    return tuple(val(r,x) for r in m[1])

def index_inverse(m):
    if m[0]!='formula' or m[2] or max(len(r[1]) for r in m[1])>3:return m
    known=set();todo=list(D);plan=[]
    while todo:
        i=min(todo,key=lambda i:len(set(m[1][i][1])-known))
        r=m[1][i];todo.remove(i)
        fixed=tuple(j for j in r[1] if j in known)
        free=tuple(j for j in r[1] if j not in known)
        lookup={}
        for key in product(V,repeat=len(r[1])):
            x=sub((0,)*6,r[1],key)
            label=(val(r,x),)+tuple(x[j] for j in fixed)
            lookup.setdefault(label,[]).append(tuple(x[j] for j in free))
        known.update(free);plan.append((i,fixed,free,lookup))
    if len(known)<4:return m
    return ('join',m[1],plan,tuple(sorted(set(D)-known)))

def previous(m,x):
    if m[0]=='table':
        _,s,_,b=m
        for key in b.get(tuple(x[i] for i in s),()):
            yield sub(x,s,key)
    elif m[0]=='join':
        partial=[(0,)*6]
        for i,fixed,free,lookup in m[2]:
            out=[]
            for p in partial:
                key=(x[i],)+tuple(p[j] for j in fixed)
                for values in lookup.get(key,()):
                    out.append(sub(p,free,values))
                    if len(out)>=80:break
                if len(out)>=80:break
            if not out:return
            partial=out
        if not m[3]:yield from partial
        else:
            for p in partial:
                for key in product(V,repeat=len(m[3])):yield sub(p,m[3],key)
    elif m[2]:
        yield tuple(val(r,x) for r in m[2])

def meet(ms,start,goal,query,banned):
    # Expand the cheaper frontier. A partial inverse is sound but incomplete.
    front=[start];back=[goal];f={start:()};b={goal:()}
    fw=bw=0;work=0
    cap=11500 if all(m[0]=='table' for m in ms) else 6400
    while front and fw+bw<16 and work<cap:
        rev=back and len(back)<len(front) and bw<7
        nxt=[]
        if rev:
            bw+=1
            for x in back:
                for a,m in enumerate(ms):
                    if m[0]=='unknown':continue
                    work+=1
                    for z in previous(m,x):
                        if z in b:continue
                        b[z]=(a,)+b[x]
                        if z in f and f[z]+b[z] not in banned:return f[z]+b[z]
                        nxt.append(z)
                    if len(nxt)>4500:break
                if work>=cap or len(nxt)>4500:break
            back=nxt
        else:
            fw+=1
            for x in front:
                for a,m in enumerate(ms):
                    work+=1
                    if m[0]=='unknown':
                        z=query(x,a)
                        if z is None:continue
                    else:z=step(m,x)
                    if z in f:continue
                    f[z]=f[x]+(a,)
                    if z in b and f[z]+b[z] not in banned:return f[z]+b[z]
                    nxt.append(z)
                if work>=cap:break
            front=nxt
    return None

def solve(memory,probe,start,goal,limit):
    if start==goal:return []
    if memory is None and limit>=255:
        memory=discover(probe,limit);limit-=255
    cache={}
    def query(x,a):
        nonlocal limit
        if (x,a) not in cache:
            if limit<=0:return None
            limit-=1;cache[x,a]=probe(x,a)
        return cache[x,a]
    if memory:
        ms,laws,alts,_=memory
        ms=list(ms)
        for a,amb in enumerate(alts):
            if not amb:continue
            rules=list(laws[a])
            candidates={i:list(opts) for i,opts in amb.items()}
            rng=random.Random(531)
            for k in range(8):
                x=start if not k else tuple(rng.randrange(7) for _ in D)
                y=query(x,a)
                if y is None:break
                for i,opts in candidates.items():
                    opts[:]=[r for r in opts if val(r,x)==y[i]]
                    rules[i]=opts[0] if opts else None
                if all(len(v)<=1 for v in candidates.values()) and k>=2:break
            ms[a]=build(rules)
        ms=[index_inverse(m) for m in ms]
        banned=set()
        if any(m[0]!='unknown' for m in ms):
            for retry in range(2):
                path=meet(ms,start,goal,query,banned)
                if path is None:break
                x=start
                for path_length,a in enumerate(path,1):
                    y=query(x,a)
                    if y is None:return list(path)
                    if ms[a][0]!='unknown' and step(ms[a],x)!=y:
                        ms[a]=('unknown',laws[a])
                    x=y
                    if x==goal:break
                if x==goal:return list(path[:path_length])
                banned.add(path)
    # A small real-transition beam for laws that could not be identified.
    layer=[(start,())];seen={start}
    for depth in range(16):
        children=[]
        for x,p in layer:
            for a in A:
                y=query(x,a)
                if y is None:return None
                if y==goal:return list(p+(a,))
                if y not in seen:
                    seen.add(y);children.append((y,p+(a,)))
        if not children:break
        children.sort(key=lambda z:sum(u!=v for u,v in zip(z[0],goal)))
        layer=children[:max(3,min(11,limit//35))]
    return None
