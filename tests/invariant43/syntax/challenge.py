"""Reuse a synthesized tile in a new width, independently certifying every edit."""
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run, check_output
from itertools import combinations
import csv,sys
from lift import grow, law, run_all

def first(raw):
    n=len(raw[-1])
    def score(i):
        values=[row[i]for row in raw[:-1]]
        return -values.count(i),-len(set(values)),i
    return min((i for i,g in enumerate(raw[-1])if g!=i and g!=n),key=score,default=None)

def apply(rule,raw,slot):
    # Role substitution is allowed only after the extracted rule passes
    # a full-size certificate. Keep the wildcard as extra fixed symbol.
    assert law(rule) is not None
    n=len(slot)
    local={v:i for i,v in enumerate(slot+[n])}
    labels=slot+[n]
    result=[[-1]*n for row in raw]
    for new_pos,(src,unary)in enumerate(rule):
        for a,row in enumerate(raw):
            old=local[row[slot[src]]]
            result[a][slot[new_pos]]=labels[unary[old]] if old<n else n
    return result

def certify(raw,other,slot,rule):
    # Derive correspondence from local input wiring. Check every transition
    # and goal, not any finite sample of command sequences.
    n=len(slot); phi=[None]*(n+1); phi[n]=n
    for dest,(source,_)in enumerate(rule):
        phi[slot[source]]=slot[dest]
    assert sorted(phi)==list(range(n+1))
    for old,new in zip(raw,other):
        assert all(new[phi[i]]==phi[x] for i,x in enumerate(old))
    return phi

def encode(raw):
    return ' '.join(map(str,[len(raw[-1]),len(raw)-1]+sum(raw,[])))
def parse(line):
    n,m,*vals=map(int,line.split())
    return [vals[i*n:(i+1)*n] for i in range(m+1)]

def tests(root,out,rule):
    sys.path.insert(0,str(root/'tests/experience43'))
    from judge import reference
    tasks=(root/'tests/experience43/course.txt').read_text().splitlines()
    variants=[]; details=[]
    for line in tasks:
        raw=parse(line);n=len(raw[-1]);pick=first(raw)
        assert n>=len(rule)
        compiled=grow(rule,n)
        assert law(compiled) is not None
        trials=0
        best=None
        for x,y in combinations(range(n),2):
            slots=[x,y]+[k for k in range(n)if k!=x and k!=y]
            candidate=apply(compiled,raw,slots)
            phi=certify(raw,candidate,slots,compiled)
            altered=phi.index(first(candidate)) if pick is not None else None
            trials+=1
            if best is None or altered!=pick:
                best=encode(candidate),x,y,pick,altered
            if altered!=pick:break
        changed,*note=best; variants.append(changed);details.append([trials,*note])
    with TemporaryDirectory()as d:
        exe=Path(d)/'ask'
        run([root/'build/goodboy','release',exe,*sorted((root/'tools/experience43/questions').glob('*.boy'))],check=True)
        def ask(cases):
            return [r.split() for r in check_output([exe,'5576','2000000'],text=True,input='\n'.join(cases)+'\n').splitlines()]
        left=ask(tasks);right=ask(variants)
    assert len(tasks)==len(variants)==len(left)==len(right)==100
    with (out/'challenge.csv').open('w')as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow('lesson tested pivot_a pivot_b witness_before witness_after_in_old_labels answer reads trials rounds reads2 trials2 rounds2'.split())
        for idx,(old,new,a,b,note)in enumerate(zip(tasks,variants,left,right,details)):
            assert reference(old)==reference(new)==a[0]==b[0]!='?'
            wr.writerow([idx+1,*note,*a,*b[1:]])
    print('verified edits',sum(d[0] for d in details),'tasks',len(tasks),'first changed',sum(a!=b for *_,a,b in details))
    print('search reads orig and changed',sum(int(a[1])for a in left),sum(int(b[1])for b in right))
    print('less/equal/more', [sum((int(b[1])>int(a[1]))-(int(b[1])<int(a[1]))==s for a,b in zip(left,right)) for s in (-1,0,1)])
    print('highest increase',max((int(b[1])-int(a[1]),i+1,d,a,b) for i,(d,a,b) in enumerate(zip(details,left,right))))

if __name__=='__main__':
    if not __debug__:raise SystemExit('Python assertions required')
    root,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
    rules=run_all(root,out)
    for rule in rules:
        tests(root,out,rule)
