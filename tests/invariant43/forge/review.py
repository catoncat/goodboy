"""Old course only. Usage: python3 -B replay.py /path/to/racce [path/to/forge.boy]"""
from collections import Counter, deque
from pathlib import Path
from statistics import median
from subprocess import run
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import sys

here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root/'tests/invariant43'))
from proof import prove
old=(root/'tests/experience43/course.txt').read_text()
forge=Path(sys.argv[2]) if len(sys.argv)>2 else here/'forge_short.boy'
gates=[(48,76),(52,84),(221,6),(97,335),(134,12)]

def data(line):
    n,m,*xs=map(int,line.split())
    return n,m,[xs[i:i+n] for i in range(0,n*m,n)],xs[-n:]

def left(line,expr,cut):
    n,m,_,g=data(line)
    c=Counter(t for t in g if t<n)
    k,q,h=sum(c.values()),len(c),max(c.values(),default=0)
    a=n,m,k,q,h,1
    return (q*h-k if expr==221 else a[expr//36]*a[expr//6%6]-a[expr%6])<=cut

def classify(n,after):
    # Independent semantic classification. Equality with any old single
    # requirement, or with "nonempty", outranks surface-level novelty.
    size,m,arcs,g=data(after)
    kinds=Counter()
    for r in range(n,size):
        if g[r]==size: continue
        if g[r]!=r and all(t[r]==g[r] and t[g[r]]==g[r] for t in arcs):
            kinds['nonempty']+=1
            continue
        if g[r]==r and all(t[r]==r for t in arcs):
            kinds['true']+=1
            continue
        # Test equivalence to old pointed requirements on their reachable products.
        for s in range(n):
            if g[s]==size: continue
            q=[(r,s)]; seen=set(q)
            for a,b in q:
                if (a==g[r])!=(b==g[s]): break
                for t in arcs:
                    p=t[a],t[b]
                    if p not in seen:
                        seen.add(p);q.append(p)
            else:
                kinds['old']+=1;break
        else:
            kinds['other']+=1
    return kinds

def compile_probe(d,source):
    native=root/'tools/invariant43'
    (d/'probe.boy').write_text(source)
    (d/'lib.boy').write_text((native/'learn.boy').read_text().split('fn main()')[0])
    run([root/'build/goodboy','release',d/'probe',root/'tools/experience43/questions/queue.boy',
         *(native/(part+'.boy') for part in ('gate','edit','order','wire')),
         d/'lib.boy',d/'probe.boy',here/'driver.boy'],cwd=d,check=True)

reference={}
def review(d,label,source):
    compile_probe(d,source)
    for expr,cut in gates:
        elapsed=[]
        for _ in range(5):
            t=perf_counter_ns()
            rows=run([d/'probe',str(expr),str(cut)],input=old,text=True,capture_output=True,check=True).stdout.splitlines()
            elapsed.append((perf_counter_ns()-t)/1e6)
        assert len(rows)==len(old.splitlines())
        flips=set()
        bill=[0]*6; seen=Counter(); kinds=Counter(); altered=novel_flips=high=0
        for i,(line,out) in enumerate(zip(old.splitlines(),rows),1):
            *head,result=out.split(maxsplit=6)
            b=list(map(int,head))
            assert len(b)==6 and b[-1]==(left(line,expr,cut)!=left(result,expr,cut))
            if b[-1]: flips.add(i)
            bill=[x+y for x,y in zip(bill,b)]
            answer,cost=prove(line,result)
            assert answer=='=',(i,answer,cost)
            seen[answer]+=1; high=max(high,b[0])
            altered+=line.split()!=result.split()
            flags=classify(data(line)[0],result)
            assert sum(flags.values())==b[3] and not flags['true']
            kinds.update(flags)
            novel_flips+=b[-1] and bool(flags['other'])
        reference.setdefault(expr,flips)
        print(label,expr,seen['='],altered,*bill,high,*(kinds[k] for k in ('old','nonempty','other')),novel_flips,len(reference[expr]-flips),len(flips-reference[expr]),round(median(elapsed),3),flush=True)

print('group expr certifiedPairs changed reads proposals accepted used noncopy flips peakReads oldLang nonempty otherLang withOtherFlip lost gained medianMsPer100')
with TemporaryDirectory(dir=here) as tmp:
    d=Path(tmp)
    src=forge.read_text()
    point='each k in 256u {'
    assert src.count(point)==1
    review(d,'full',src)
    review(d,'copy',src.replace(point,point+' if k>=r {break;}'))
    obvious=src.replace('var symbols=last[w.goal[s]];', 'var symbols=(1u<<w.m)-1u;')
    assert obvious!=src
    review(d,'copy+nonempty',obvious.replace(point,point+' if k>=r && k%2u!=0u {continue;}'))
    review(d,'no_mutation',src.replace(point,point+' if k>=r && k%2u!=0u {continue;}'))
    review(d,'wider',src.replace('if k>=3u*r {break;}',''))
