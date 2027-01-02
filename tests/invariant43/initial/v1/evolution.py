"""Turn a failed bias check into a learned replacement, using only labelled transition behaviour."""
from collections import deque
from subprocess import check_output,run
from pathlib import Path
from time import perf_counter_ns
from statistics import median
import sys, tempfile, csv

def dataset(text):
    for st in text.splitlines():
        n,m,*v=map(int,st.split())
        yield [list(v[i*n:(i+1)*n]) for i in range(m+1)]
def encode(t):
    return ' '.join(map(str,[len(t[-1]),len(t)-1]+sum(t,[])))
def propose(t,x,j,q):
    # One arc may lead to an extra vertex. The latter borrows an outgoing tuple.
    # q ranges over the entire world. No precondition that q matches the old destination.
    n=len(t[-1])
    v=[r+[r[q]] for r in t[:-1]]
    v[j][x]=n
    v.append([g if g<n else n+1 for g in t[-1]]+[n+1])
    return v
def certify(t,v):
    # Stronger than equal optimal programs. Require every old state's full,
    # labelled observation language to agree, even for wildcard origins.
    n=len(t[-1])
    goals=set(t[-1])-{n}
    if any(v[-1][p]!=(g if g<n else n+1) for p,g in enumerate(t[-1])) or v[-1][-1]!=n+1:
        return False,-1,0,None
    seen={(i,i) for i in range(n)}
    todo=deque((i,i,i,'') for i in range(n))
    paid=0
    while todo:
        i,p,r,s=todo.popleft()
        if p!=r and (p in goals or r in goals):
            return False,len(seen),paid,(i,s,p,r)
        for a in range(len(t)-1):
            pair=(t[a][p],v[a][r]); paid+=2
            if pair not in seen:
                seen.add(pair)
                todo.append((i,*pair,s+chr(97+a)))
    return True,len(seen),paid,None
def order(t):
    n=len(t[-1]); T=t[:-1]
    def key(x):
        V=[r[x] for r in T]
        return -V.count(x),-len(set(V)),x
    return sorted((i for i,g in enumerate(t[-1]) if g not in (i,n)),key=key)
def stress(t):
    # Use an actual bias reversal if possible. Otherwise keep the first proof.
    n=len(t[-1]); ranking=order(t); tests=checks=passed=0; false=None; best=None
    if n<64:
        for x in ranking[:2]:
            for j in range(len(t)-1):
                for q in range(n):
                    v=propose(t,x,j,q); tests+=1
                    ok,pairs,paid,example=certify(t,v); checks+=paid
                    if not ok:
                        if not false:false=(x,j,q,example)
                        continue
                    passed+=1
                    o=order(v)
                    event=(v,x,j,q,pairs,ranking[0],o[0])
                    if not best:best=event
                    if o[0]!=ranking[0]:return event,tests,checks,passed,false
    return best,tests,checks,passed,false

def execute(exe,data,policy,limit):
    start=perf_counter_ns()
    answer=check_output([exe,str(policy),str(limit)],input=data)
    rows=[(r[0],*map(int,r[1:4]),*r[4:]) for r in (q.split() for q in answer.decode().splitlines())]
    return rows,perf_counter_ns()-start
def payload(cases):
    return ('\n'.join(encode(w)for w in cases)+'\n').encode()
def train(exe,ws,out):
    start=perf_counter_ns()
    stressors=[stress(w) for w in ws]
    print('probe_ms',round((perf_counter_ns()-start)/1e6,3),'total candidates, product reads, proved',*(sum(s[j]for s in stressors)for j in (1,2,3)))
    raw=payload(ws)
    alternate=payload([e[0]if e else w for w,(e,*_) in zip(ws,stressors)])
    (out/'changed.txt').write_bytes(alternate)
    with (out/'discovery.csv').open('w')as f:
        a=csv.writer(f,lineterminator='\n')
        a.writerow('index tests reads certified x j q closure was now refuted'.split())
        for i,(e,tests,paid,count,false)in enumerate(stressors):
            a.writerow([i+1,tests,paid,count,*(e[1:] if e else ['']*6),repr(false)])
    print('cases with a proof',sum(bool(e)for e,*_ in stressors),'first witness changed',sum(int(e[-1]!=e[-2])for e,*_ in stressors if e))
    result={}
    for code in [0,68,81,82,83,84,85,86]:
        a,_=execute(exe,raw,code,2_000_000)
        b,_=execute(exe,alternate,code,2_000_000)
        assert len(a)==len(b)==len(ws)
        for old,new in zip(a,b): assert old[0]==new[0] and old[0]!='?'
        if code==0:gold=[r[0]for r in a]
        assert [r[0]for r in a]==gold
        stability=sum(x[4]!=y[4]for x,y in zip(a,b))
        cost=sum(x[1] for x in a)
        worst=sum(max(x[1],y[1]) for x,y in zip(a,b))
        result[code]=a,b,stability,cost,worst
        print(code,'drift raw adversarial',stability,cost,worst)
    with (out/'paired.csv').open('w')as f:
        a=csv.writer(f,lineterminator='\n')
        a.writerow('case code old reads trials calls witnesses new reads2 trials2 calls2 witnesses2'.split())
        for code,(xs,ys,*_)in result.items():
            for i,(u,v) in enumerate(zip(xs,ys)):a.writerow([i+1,code,*u,*v])
    def score(k):
        a,b,drift,orig,worst=result[k]
        return sum(20000*(x[1]+64)//(x[1]+y[1]+128) for x,y in zip(a,result[0][0]))
    print('relative',[(k,score(k)) for k in result])
    code=min(result,key=lambda k:(result[k][2],score(k)))
    base=min(result,key=score)
    print('chosen',code,'no stress',base, 'total paired training reads',sum(r[1] for a,b,*_ in result.values() for r in a+b))
    print('after removal of normalization, no stress',min(result,key=lambda k:result[k][3]))
    return code

def main(root,out):
    out.mkdir(exist_ok=True,parents=True)
    system=root/'tests/experience43'
    ws=list(dataset((system/'course.txt').read_text()))
    with tempfile.TemporaryDirectory()as d:
        exe=Path(d)/'repair'
        tracer=Path(d)/'trace'
        run([sys.executable,'-B',Path(__file__).with_name('build.py'),root,tracer,'trace'],check=True)
        run([sys.executable,'-B',Path(__file__).with_name('build.py'),root,exe],check=True)
        choice=train(tracer,ws,out)
        (out/'learned').write_text(str(choice)+'\n')
        sys.path.insert(0,str(system))
        from judge import reference
        for family in ('exam-c','exam-d'):
            exam=list(dataset((system/(family+'.txt')).read_text()))
            gold=[reference(encode(t))for t in exam]
            for cap in (50_000,2_000_000):
                for policy in (0,68,choice):
                    recs,ns=execute(exe,payload(exam),policy,cap)
                    assert len(recs)==len(gold) and all(r[0]==g or r[0]=='?' for r,g in zip(recs,gold))
                    print(family,cap,policy,sum(x[0]!='?'for x in recs),sum(x[1] for x in recs),round(ns/1e6,3))
if __name__=='__main__':
    main(*[Path(x).resolve()for x in sys.argv[1:]])
