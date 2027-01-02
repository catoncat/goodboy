"""Falsifiable local transition models and checked graph search."""
from random import Random
from itertools import product, combinations
from collections import Counter
D=range(6)
A=range(5)
V=range(7)
PAIRS=list(combinations(D,2))

def design():
    r=Random(1749)
    perms=[r.sample(V,7) for _ in D]
    rows=[tuple(p[(x+i*y)%7] for i,p in enumerate(perms)) for x in V for y in V]
    r.shuffle(rows)
    return rows+[tuple(r.randrange(7) for _ in D) for j in range(2)]

def features(s):
    return [1,*s,*[x*x%7 for x in s],*[s[i]*s[j]%7 for i,j in PAIRS]]

def linear(rows,n):
    # Simultaneously interpolate six outputs over the alphabet field.
    m=[features(x)[:n]+list(y) for x,y in rows]
    piv=[]
    for k in range(n):
        j=len(piv)
        p=next((t for t in range(j,len(m)) if m[t][k]),None)
        if p is None: continue
        m[j],m[p]=m[p],m[j]
        a=m[j]; inv=pow(a[k],-1,7)
        a=m[j]=[(x*inv)%7 for x in a]
        for t,b in enumerate(m):
            if t!=j and b[k]:
                f=b[k]; m[t]=[(x-f*y)%7 for x,y in zip(b,a)]
        piv.append(k)
    ans=[]
    for i in D:
        if any(b[n+i] for b in m[len(piv):]):ans.append(None);continue
        c=[0]*n
        for k,b in zip(piv,m):c[k]=b[n+i]
        ans.append(tuple(c))
    return ans

def branch(rows,i):
    # Candidate laws: output is an arbitrary one-symbol recoding, or
    # one symbol selects a copy/translation/reflection of another.
    opts=[]
    for k in D:
        groups=[[] for _ in V]
        for s,y in rows:groups[s[k]].append((s,y[i]))
        parts=[]
        for g in groups:
            if not g:break
            x,v=g[0]
            if all(u==v for t,u in g):parts.append([(-1,0,v)]);continue
            found=[]
            for j in D:
                if k==j:continue
                for f in (1,6,2,3,4,5):
                    b=(v-x[j]*f)%7
                    if all((t[j]*f+b)%7==u for t,u in g):
                        found.append((j,f,b))
            if not found:break
            parts.append(found)
        if len(parts)==7:
            freq=Counter(f for group in parts for f in group)
            parts=[min(group,key=lambda f:(-freq[f],f[1]!=1,f[2]!=0)) for group in parts]
            opts.append((len(set(parts))+len(set(p[0] for p in parts)),k,parts))
    if opts:
        _,k,parts=min(opts)
        return ('b',k,tuple(parts))

def fit(rows):
    c=linear(rows,7)
    if None in c:
        z=linear(rows,28)
        c=[x or y for x,y in zip(c,z)]
    out=[]
    for i,x in enumerate(c):
        if x:
            out.append(('p',x));continue
        h=branch(rows,i)
        if not h:
            candidates=[]
            for delta in (False,True):
                for j,k in PAIRS:
                    if delta and i in (j,k):continue
                    table=[-1]*49
                    for s,y in rows:
                        key=s[j]*7+s[k]
                        v=(y[i]-s[i])%7 if delta else y[i]
                        if table[key] not in (-1,v):break
                        table[key]=v
                    else:
                        if -1 not in table:
                            candidates.append(('t',j,k,bytes(table),i if delta else -1))
            h=('v',tuple(candidates)) if candidates else None
        out.append(h)
    return tuple(out)

def predict(h,s):
    if h[0]=='p':
        c=h[1]
        return sum(a*b for a,b in zip(c,features(s)))%7
    if h[0]=='b':
        j,f,b=h[2][s[h[1]]]
        return (s[j]*f+b)%7
    return (h[3][s[h[1]]*7+s[h[2]]]+(s[h[4]] if h[4]>=0 else 0))%7

def question(laws,ask,a,n,rng,log):
    laws=list(laws)
    for _ in range(n):
        pools=[(i,h[1]) for i,h in enumerate(laws) if h and h[0]=='v']
        if not pools:break
        def quality(s):
            score=0
            for i,hs in pools:
                counts=[0]*7
                for h in hs:counts[predict(h,s)]+=1
                score+=len(hs)**2-sum(c*c for c in counts)
            return score
        x=max((tuple(rng.randrange(7) for _ in D) for _ in range(24)),key=quality)
        y=ask(x,a)
        if y is None:break
        for i,hs in pools:
            kept=tuple(h for h in hs if predict(h,x)==y[i])
            if len(kept)<len(hs) and log is not None:
                bad=next(h for h in hs if predict(h,x)!=y[i])
                log.append((i,x,bad[1:3],bad[4],predict(bad,x),y[i],len(hs),len(kept)))
            laws[i]=('v',kept) if kept else None
        if all(not h or h[0]!='v' or len(h[1])==1 for h in laws):break
    return tuple(laws)

def resolve(laws,ask,a):
    if any(h and h[0]=='v' for h in laws):
        laws=question(laws,ask,a,9,Random(800+a),None)
    return tuple((h[1][0] if h[1] else None) if h and h[0]=='v' else h for h in laws)

def discover(probe,limit):
    xs=design(); m=[]; report=[]
    for a in A:
        rows=[(s,probe(s,a)) for s in xs[:min(limit//5,49)]]
        if len(rows)<49: return ([],['insufficient data'])
        trial=linear(rows[:12],7)
        failure=None
        for i in D:
            if trial[i] is None:continue
            for s,y in rows[12:]:
                u=predict(('p',trial[i]),s)
                if u!=y[i]:
                    failure=(i,s,u,y[i]);break
            if failure:break
        laws=fit(rows)
        log=[]
        if any(h and h[0]=='v' for h in laws):
            laws=question(laws,probe,a,min(2,limit//5-49),Random(600+a),log)
        elif limit//5>=51:
            for x in xs[49:]:
                y=probe(x,a)
                rows.append((x,y))
                if any(h and h[0]!='v' and predict(h,x)!=y[i] for i,h in enumerate(laws)):
                    laws=fit(rows)
        m.append(laws)
        if not failure:
            for s,y in rows:
                if s!=y:
                    i=next(i for i in D if s[i]!=y[i])
                    failure=(i,s,s[i],y[i]);break
        report.append((a,failure,tuple(h[0] if h else '?' for h in laws),log[:2]))
    return (m,report)

def explain(memory):
    if not memory:return 'No prior probes'
    return 'Action, failed prediction (output, state, predicted, observed), fitted outputs (p polynomial, b conditional, v competing two-input tables, ? unknown. Last field: output, test state, pair, added input (-1 none), forecast, observation, counts before/after). Known laws generate search edges.\n'+repr(memory[1])[:2650]

from operator import itemgetter
from collections import deque

def support(h):
    if h[0]=='t':return {h[1],h[2]}|({h[4]} if h[4]>=0 else set())
    if h[0]=='b':return {h[1]}|{j for j,f,b in h[2] if j>=0}
    c=h[1]
    ans={j for j in D if c[1+j]}
    if len(c)>7:
        ans.update(j for j in D if c[7+j])
        for q,p in zip(c[13:],PAIRS):
            if q:ans.update(p)
    return ans

def identity(i):
    return ('p',tuple([0]+[int(i==j) for j in D]))

def invert(laws):
    if not all(h[0]=='p' and len(h[1])==7 for h in laws):return
    m=[list(h[1][1:])+[-h[1][0]]+[int(j==i) for j in D] for i,h in enumerate(laws)]
    piv=[]
    for col in D:
        j=len(piv)
        p=next((i for i in range(j,6) if m[i][col]),None)
        if p is None:continue
        piv.append(col)
        m[p],m[j]=m[j],m[p]
        v=pow(m[j][col],-1,7)
        m[j]=[u*v%7 for u in m[j]]
        for i in D:
            if i!=j and m[i][col]:
                m[i]=[(x-m[i][col]*y)%7 for x,y in zip(m[i],m[j])]
    forms=[make_row(('p',tuple(r[6:]))) for r in m]
    if len(piv)==6:
        a,b,c,d,e,f=forms
        return lambda s:((a(s),b(s),c(s),d(s),e(s),f(s)),)
    if len(piv)<4:return None
    free=[i for i in D if i not in piv]
    checks=forms[len(piv):]
    offsets=[]
    for vals in product(V,repeat=len(free)):
        t=[0]*6
        for i,v in zip(free,vals):t[i]=v
        for i,row in zip(piv,m):t[i]=-sum(row[k]*t[k] for k in free)%7
        offsets.append(t)
    def back(s):
        if any(fn(s) for fn in checks):return ()
        x=[0]*6
        for j,fn in zip(piv,forms):x[j]=fn(s)
        return [tuple((v+w)%7 for v,w in zip(x,t)) for t in offsets]
    return back

def triangular(laws,write):
    remaining=set(write); order=[]
    while remaining:
        for i in sorted(remaining):
            h=laws[i]
            if (support(h)-{i})&remaining:continue
            if h[0]=='t' and h[4]==i:
                order.append((i,1,make_row(h)))
            elif h[0]=='p' and len(h[1])==7 and h[1][i+1]:
                order.append((i,pow(h[1][i+1],-1,7),make_row(h)))
            else:continue
            remaining.remove(i)
            break
        else:return None
    def rev(s):
        x=list(s)
        for i,inv,fn in order:
            x[i]=0
            x[i]=(s[i]-fn(x))*inv%7
        return (tuple(x),)
    return rev

def make_row(h):
    scope=sorted(support(h))
    if not scope:
        v=predict(h,(0,)*6)
        return lambda s:v
    if len(scope)<=2:
        get=itemgetter(*scope)
        d={}
        for u in product(V,repeat=len(scope)):
            x=[0]*6
            for i,t in zip(scope,u):x[i]=t
            d[get(x)]=predict(h,x)
        return lambda s:d[get(s)]
    if h[0]=='t':
        _,j,k,tab,i=h
        return lambda s:(tab[s[j]*7+s[k]]+s[i])%7
    if h[0]=='b':
        k,parts=h[1:]
        def fn(s):
            j,f,b=parts[s[k]]
            return (s[j]*f+b)%7
        return fn
    if h[0]=='p' and len(h[1])==7:
        b,c,d,e,f,g,k=h[1]
        return lambda s:(b+c*s[0]+d*s[1]+e*s[2]+f*s[3]+g*s[4]+k*s[5])%7
    return lambda s:predict(h,s)

def direct(laws):
    a,b,c,d,e,f=map(make_row,laws)
    return lambda s:(a(s),b(s),c(s),d(s),e(s),f(s))

def compile_action(laws):
    if not all(laws):return None,None
    write=[i for i,h in enumerate(laws) if h!=identity(i)]
    if not write:return (lambda s:s),(lambda s:(s,))
    involved=sorted(set(write).union(*(support(laws[i]) for i in write)))
    if len(involved)<=3:
        get=itemgetter(*involved)
        tab={}; rev={}
        fs=[make_row(laws[i]) for i in write]
        for u in product(V,repeat=len(involved)):
            x=[0]*6
            for i,t in zip(involved,u):x[i]=t
            key=get(x)
            before=tuple(x[i] for i in write)
            after=tab[key]=tuple(fn(x) for fn in fs)
            for i,t in zip(write,after):x[i]=t
            rev.setdefault(get(x),[]).append(before)
        def change(s,vals):
            u=list(s)
            for k,v in zip(write,vals):u[k]=v
            return tuple(u)
        def forward(s):return change(s,tab[get(s)])
        def inverse(s):return [change(s,u) for u in rev.get(get(s),())]
        return forward,inverse
    return direct(laws),invert(laws) or triangular(laws,write)

def meet(ops,start,goal,cap):
    left={start:()};right={goal:()}
    f=[start];b=[goal]
    df=db=0; total=0
    back=[(a,r) for a,(_,r) in enumerate(ops) if r]
    front=[(a,t) for a,(t,_) in enumerate(ops) if t]
    while f and df+db<16 and total<cap:
        if b and back and db<7 and (len(b)<=len(f) and db<=df+1):
            nxt=[]
            for s in b:
                for a,r in back:
                    for t in r(s):
                        if t in right:continue
                        p=(a,)+right[s]
                        if t in left:return left[t]+p
                        right[t]=p;nxt.append(t)
                total+=5
                if total>=cap:break
            b=nxt;db+=1
        else:
            nxt=[]
            for s in f:
                for a,op in front:
                    t=op(s)
                    if t in left:continue
                    p=left[s]+(a,)
                    if t in right:return p+right[t]
                    left[t]=p;nxt.append(t)
                total+=5
                if total>=cap:break
            f=nxt;df+=1
    return None

def solve(memory,probe,start,goal,limit):
    if start==goal:return []
    cache={}
    def observe(s,a):
        nonlocal limit
        key=(s,a)
        if key not in cache:
            if limit<=0:return
            limit-=1
            cache[key]=probe(s,a)
        return cache[key]
    if memory is None and limit>=255:
        memory=discover(observe,255)
    ops=[compile_action(resolve(h,observe,a)) for a,h in enumerate(memory[0])] if memory and memory[0] else [(None,None)]*5
    slow=sum(h is not None and h[0]=='p' and len(h[1])>7 and len(support(h))>2
             for action in (memory[0] if memory else []) for h in action)
    path=meet(ops,start,goal,14000 if not slow else max(900,6000//slow))
    if path:
        s=start
        for a in path:
            s=observe(s,a)
            if s is None:return
        if s==goal:return list(path)
    q=deque([(start,())]);seen={start}
    while q and limit:
        s,path=q.popleft()
        for a in A:
            t=observe(s,a)
            if t is None:return
            if t==goal:return list(path+(a,))
            if t not in seen and len(path)<15:
                q.append((t,path+(a,)));seen.add(t)
