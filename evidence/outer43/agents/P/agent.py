"""Learn scalar mechanisms, then join two frontiers through their preimages."""
import random
from itertools import product

D=range(6)
A=range(5)
V=range(7)
PAIRS=[(i,j) for i in D for j in D if i<=j]

def features(x,deg):
    return [1,*x]+([x[i]*x[j]%7 for i,j in PAIRS] if deg==2 else [])

def regress(X,Y,deg):
    # One elimination for all outputs; an inconsistent output cannot veto its siblings.
    rows=[features(x,deg)+list(y) for x,y in zip(X,Y)]
    n=len(rows[0])-6
    if len(rows)<n:return [None]*6
    for k in range(n):
        p=next((j for j in range(k,len(rows)) if rows[j][k]),None)
        if p is None:return [None]*6
        rows[k],rows[p]=rows[p],rows[k]
        q=pow(rows[k][k],-1,7)
        b=rows[k]=[v*q%7 for v in rows[k]]
        for j,r in enumerate(rows):
            if j!=k and (q:=r[k]):
                rows[j]=[(u-q*v)%7 for u,v in zip(r,b)]
    return [None if any(r[n+i] for r in rows[n:]) else tuple(rows[k][n+i] for k in range(n)) for i in D]

def branch(X,y):
    # Repeated programs in different contexts provide evidence for the switch.
    best=None
    for g in D:
        rules=[]
        for h in V:
            ids=[k for k,x in enumerate(X) if x[g]==h]
            if len(ids)<4:break
            p=ids[0]
            if all(y[k]==y[p] for k in ids):
                rules.append((0,0,y[p]));continue
            opts=[]
            for i in D:
                if i==g:continue
                t=next((k for k in ids if X[k][i]!=X[p][i]),None)
                if t is None:continue
                m=(y[t]-y[p])*pow((X[t][i]-X[p][i])%7,-1,7)%7
                c=(y[p]-m*X[p][i])%7
                if all((m*X[k][i]+c)%7==y[k] for k in ids):
                    opts.append((i,m,c))
            if not opts:break
            rules.append(min(opts,key=lambda o:(o not in rules,o[1]!=1,o[2]!=0)))
        if len(rules)==7:
            item=(len(set(rules)),g,tuple(rules))
            if best is None or item<best:best=item
    if best:return ('switch',best[1],best[2])

def table(X,y):
    options=[]
    for i in D:
        for j in range(i+1,6):
            t=[0]*49
            for x,v in zip(X,y):t[x[i]*7+x[j]]=v
            if all(t[x[i]*7+x[j]]==v for x,v in zip(X,y)):
                options.append(('pair',i,j,bytes(t)))
    return options

def piece(X,Y,idx,cheap=False):
    # Fit all coordinates jointly on either side of a candidate cut.
    def fit(ids):
        xs=[X[u] for u in ids[:11]]
        ys=[(Y[u][idx],)*6 for u in ids[:11]]
        q=regress(xs,ys,1)[0]
        if q and all(scalar(('linear',q),X[u])==Y[u][idx] for u in ids[11:]):return q
    for i in D:
        for j in range(i):
            ids=[u for u,x in enumerate(X) if x[i]!=x[j]]
            sample=[Y[u][idx] for u in ids]
            if len(set(sample))<2:continue
            p=fit(ids)
            if p:
                ds={(y[idx]-scalar(('linear',p),x))%7 for x,y in zip(X,Y) if x[i]==x[j]}
                if len(ds)==1:return ('eq',i,j,p,ds.pop())

    if cheap:return None
    for g in D:
        for k in (3,4,2,5):
            sides=[[u for u,x in enumerate(X) if (x[g]<k)==b] for b in (False,True)]
            b=fit(sides[0])
            if b and (c:=fit(sides[1])):return ('cut',g,k,b,c)

def scope(r):
    if r[0]=='pair':return {r[1],r[2]}
    if r[0]=='cut':return {r[1]}|scope(('linear',r[3]))|scope(('linear',r[4]))
    if r[0]=='eq':return {r[1],r[2]}|scope(('linear',r[3]))
    if r[0]=='switch':return {r[1]}|{i for i,m,c in r[2] if m}
    c=r[1]
    return {i for i in D if c[i+1]}|{i for pair,m in zip(PAIRS,c[7:]) if m for i in pair}

def scalar(r,x):
    if r[0]=='pair':return r[3][x[r[1]]*7+x[r[2]]]
    if r[0]=='cut':return scalar(('linear',r[3+(x[r[1]]<r[2])]),x)
    if r[0]=='eq':return (scalar(('linear',r[3]),x)+r[4]*(x[r[1]]==x[r[2]]))%7
    if r[0]=='switch':
        i,m,c=r[2][x[r[1]]]
        return (m*x[i]+c)%7
    q=r[1]
    return (q[0]+sum(q[i+1]*x[i] for i in D)+sum(m*x[i]*x[j] for (i,j),m in zip(PAIRS,q[7:]) if m))%7

def compile_row(r):
    ids=tuple(sorted(scope(r)))
    if len(ids)<=3:
        x=[0]*6;tab={}
        for key in product(V,repeat=len(ids)):
            for i,u in zip(ids,key):x[i]=u
            tab[key]=scalar(r,x)
        if len(ids)==1:
            i=ids[0];t=tuple(tab[v,] for v in V)
            if t==tuple(V):return lambda x:x[i]
            return lambda x:t[x[i]]
        if len(ids)==2:
            i,j=ids
            return lambda x:tab[x[i],x[j]]
        if len(ids)==3:
            i,j,k=ids
            return lambda x:tab[x[i],x[j],x[k]]
        return lambda x:tab[()]
    if r[0]=='linear':
        c,a,b,d,e,f,g=r[1]
        return lambda x:(c+a*x[0]+b*x[1]+d*x[2]+e*x[3]+f*x[4]+g*x[5])%7
    return lambda x:scalar(r,x)

def build(rows):
    a,b,c,d,e,f=map(compile_row,rows)
    return lambda x:(a(x),b(x),c(x),d(x),e(x),f(x))

def inverse(rows,X,Y):
    # Either an algebraic inverse, or an exhaustive finite relation on the affected factors.
    if all(r[0]=='linear' for r in rows):
        q=regress(Y,X,1)
        if all(q):return ('linear',[('linear',r) for r in q])
    changed=tuple(i for i,r in enumerate(rows) if r!=identity(i))
    ids=tuple(sorted(set(changed).union(*(scope(rows[i]) for i in changed))))
    if len(ids)>4:
        if all(len(scope(r))==1 for r in rows):
            back=[None]*6
            for j,r in enumerate(rows):
                i,=scope(r)
                vs=[scalar(r,(k,)*6) for k in V]
                if len(set(vs))!=7:return None
                back[i]=('switch',j,tuple((0,0,vs.index(k)) for k in V))
            if all(back):return ('linear',back)
        return None
    f=build(rows);x=[0]*6;rev={}
    for values in product(V,repeat=len(ids)):
        for i,v in zip(ids,values):x[i]=v
        y=f(x)
        key=bytes(y[i] for i in ids)
        rev.setdefault(key,bytearray()).extend(values)
    # Compact reverse adjacency; each local index fits in two bytes.
    index=bytearray();data=bytearray()
    for key in product(V,repeat=len(ids)):
        index.extend(len(data).to_bytes(2,'little'))
        data.extend(rev.get(bytes(key),b''))
    index.extend(len(data).to_bytes(2,'little'))
    return ('local',ids,bytes(index),bytes(data))

def identity(i):
    return ('linear',(0,)+tuple(int(j==i) for j in D))

def learn(probe,limit):
    rng=random.Random(91933)
    # Every pair sees all 49 combinations. Scramble labels to break linear aliases.
    labels=[rng.sample(V,7) for i in D]
    X=[tuple(labels[i][(u+i*v)%7] for i in D) for v in V for u in V]
    X.append(tuple(rng.randrange(7) for i in D))
    # Full-rank first hypothesis; challenge it with a diagonal intervention.
    for j in range(6,49):
        X[6],X[j]=X[j],X[6]
        if all(regress(X[:7],X[:7],1)):break
    X.insert(7,(rng.randrange(7),)*6)
    events=[];models=[];spent=0
    for a in A:
        Y=[]
        def sample(n):
            nonlocal spent
            while len(Y)<n and spent<limit:
                Y.append(probe(X[len(Y)],a));spent+=1
        sample(14)
        if len(Y)<14:
            models.append((None,None));continue
        first=regress(X[:7],Y[:7],1)
        q=regress(X,Y,1)
        if not all(q):
            sample(51)
            q=regress(X,Y,1)
        rows=[('linear',c) if c else None for c in q]
        if not all(rows) and len(Y)>=35:
            quad=regress(X,Y,2)
            for i,r in enumerate(rows):
                if r:continue
                if quad[i]:rows[i]=('quadratic',quad[i])
                else:
                    ys=[y[i] for y in Y]
                    rows[i]=branch(X[:len(Y)],ys)
                    if not rows[i] and len(Y)>=51:
                        opts=table(X,ys)
                        if rows.count(None)<=2:
                            rows[i]=piece(X,Y,i)
                            if rows[i]:continue
                        if opts:rows[i]=('options',opts) if len(opts)>1 else opts[0]
                        if not rows[i]:break
        inv=None
        if all(rows):
            if not any(r[0]=='options' for r in rows):inv=inverse(rows,X[:len(Y)],Y)
        else:rows=None
        models.append((rows,inv))
        miss=None
        for k,y in enumerate(Y):
            for i in D:
                if first[i] and (p:=scalar(('linear',first[i]),X[k]))!=y[i]:
                    miss=(X[k],i,p,y[i]);break
            if miss:break
        events.append((a,len(Y),X[0],Y[0],miss))
    return {'models':models,'events':events,'count':spent}

def discover(probe,limit):
    return learn(probe,min(256,limit))

def explain(memory):
    out=[]
    for a,n,x,y,miss in memory['events']:
        rows,inv=memory['models'][a]
        desc='unresolved' if not rows else ', '.join(str(i)+'='+str(r) for i,r in enumerate(rows) if r!=identity(i))
        desc=desc[:365]
        out.append(f'action {a}, n={n}, {x} -> {y}. affine contradiction (state,output,predicted,observed)={miss}. {desc}. reverse={inv[0] if inv else "disabled"}')
    return ('Reverse relations grow the goal frontier. Replay proposed joins with the oracle. Coefficients mod 7: constant, inputs, then i<=j products.\n'+'\n'.join(out))[:3000]

def backward(inv):
    if inv[0]=='linear':
        f=build(inv[1])
        return lambda y:(f(y),)
    _,ids,index,data=inv;n=len(ids)
    def pre(y):
        k=0
        for i in ids:k=k*7+y[i]
        k*=2
        p=data[index[k]+256*index[k+1]:index[k+2]+256*index[k+3]]
        x=list(y)
        for k in range(0,len(p),n):
            for j,i in enumerate(ids):x[i]=p[k+j]
            yield tuple(x)
    return pre

def solve(memory,probe,start,goal,limit):
    if start==goal:return []
    if memory is None:
        memory=learn(probe,min(255,limit//3*2))
        limit-=memory['count']
    models=[]
    for a,(rows,inv) in enumerate(memory['models']):
        if rows and any(r[0]=='options' for r in rows):
            rows=list(rows)
            for i,r in enumerate(rows):
                if r[0]!='options':continue
                opts=r[1]
                for k in range(16):
                    if len(opts)<=1 or not limit:break
                    x=tuple((u+k*(j+1)+k*k*(j+2))%7 for j,u in enumerate(start))
                    z=probe(x,a)[i];limit-=1
                    opts=[o for o in opts if scalar(o,x)==z]
                if not opts:rows=None;break
                rows[i]=opts[0]
            if rows:inv=inverse(rows,[],[])
        models.append((rows,inv))
    fs=[build(r) if r else None for r,v in models]
    bs=[backward(v) if v else None for r,v in models]
    real={};seen={start:()};tail={goal:()};front=[start];back=[goal]
    def ask(x,a):
        nonlocal limit
        if (x,a) not in real:
            if not limit:return None
            real[x,a]=probe(x,a);limit-=1
        return real[x,a]
    def check(path):
        x=start
        for a in path:
            x=ask(x,a)
            if x is None:return None
        if x==goal:return list(path)
    if all(fs):
        for depth in range(5):
            new=[]
            for x in front:
                for a,f in enumerate(fs):
                    y=f(x)
                    if y in seen:continue
                    seen[y]=seen[x]+(a,)
                    if y in tail:
                        path=check(seen[y]+tail[y])
                        if path:return path
                    new.append(y)
            front=new
            new=[]
            for y in back:
                for a,b in enumerate(bs):
                    if not b:continue
                    for x in b(y):
                        if x in tail:continue
                        tail[x]=(a,)+tail[y]
                        if x in seen:
                            path=check(seen[x]+tail[x])
                            if path:return path
                        new.append(x)
                if len(tail)>6000:break
            back=new
    # A bounded forward search can also connect to a partial reverse relation.
    def distance(x):
        return sum(u!=v for u,v in zip(x,goal))
    if not all(fs):
        seen={start:()};front=[start]
    for _ in range(11):
        if not front or not limit:break
        front.sort(key=distance)
        new=[]
        for x in front[:350 if all(fs) else max(4,min(24,limit//(max(1,fs.count(None))*7)))]:
            if len(seen[x])>=16:continue
            for a,f in enumerate(fs):
                y=f(x) if f else ask(x,a)
                if y is None or y in seen:continue
                seen[y]=seen[x]+(a,)
                if y in tail and len(seen[y])+len(tail[y])<=16:
                    path=check(seen[y]+tail[y])
                    if path:return path
                new.append(y)
        front=new
    return None
