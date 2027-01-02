"""Replay the complete native training ledger. Standard-library Python, no held-out input."""
from collections import Counter
from pathlib import Path
from sys import argv

def basis(line):
    n,m,*tail=map(int,line.split())
    assert len(tail)==n*(m+1)
    counts=Counter(x for x in tail[-n:] if x!=n)
    return n,m,sum(counts.values()),len(counts),max(counts.values(),default=0),1

def key(x,p):
    if p<216:
        a,z=divmod(p,36)
        b,c=divmod(z,6)
        return x[a]*x[b]-x[c]
    n,m,k,q,h,_=x
    return (m,k,q,k-q,h,h*q-k,int(k==q),k//max(1,q),m*k,m*q,m-q,m-k)[p-216]

def candidates():
    # Empty, single and ordered pairs of different features, with either orientation.
    names=[0]+list(range(1,17))
    return sorted(off+17*u+v for off in (0,289) for u in names for v in names
                  if u==0 or (v and (u-1)//2!=(v-1)//2))

ids=candidates()
assert len(ids)==482
raw=Path(argv[1]).read_text().splitlines()
src=list(map(basis,raw))
twins=[]
edits=[]
renamed=[]
n=len(src)
assert 0<n<=128
rows=[{} for _ in src]
printed={}
scores={}
searches=0
unknown=0
for s in Path(argv[2]).read_text().splitlines():
    tag,*args=s.split()
    if tag=='twin':
        edits.append(' '.join(args))
        twins.append(basis(edits[-1]))
    elif tag=='rename': renamed.append(' '.join(args))
    elif tag=='gate':
        mode,p,t,a,b,flips,val=map(int,args)
        printed[mode]=(val,p,t,a,b,flips)
    elif tag=='trial':
        i,r=map(int,args[:2])
        bills=tuple(map(int,args[-3:]))
        assert r not in rows[i] and len(args)==20
        def parse(t):
            word,cost,tries,calls,suffix=args[t:t+5]
            return int(cost),int(tries),int(calls),word
        data=[parse(k) for k in (2,7,12)]
        assert all(0<=price<=trial[0]<=2000000 for trial,price in zip(data,bills))
        searches+=sum(t[0] for t in data)-sum(bills)
        unknown+=sum(t[3]=='?' for t in data)
        rows[i][r]=data,bills
    elif tag=='course': course=tuple(map(int,args))
    elif tag=='score':
        r,*vals=map(int,args)
        scores[r]=vals
    elif tag=='choose': choices=tuple(map(int,args))
assert len(twins)==n and all(sorted(row)==ids for row in rows)
obs=sum(sum(row[o+3][1])+sum(row[o+15][1])-sum(row[o][1]) for row in rows for o in (0,289))
assert course[0]==n and course[3:]==(obs,searches)
print('native trials',3*n*len(ids),'unresolved',unknown,'search reads',searches,'shared observations',obs)
def changed(x,y):
    return '?' in (x[3],y[3]) or x[1:3]!=y[1:3]
def fare(x): return 4000000 if x[3]=='?' else x[0]
def objective(data):
    a,c,d=data
    worst=max(map(fare,data))
    return fare(a),worst,worst+1000000000*changed(a,c)
def loss(x): return 4000000 if x[3]=='?' else x[0]+64
def rel(x,b): return 20000*loss(x)//(b+loss(x))
for r in ids:
    sums=[0]*5
    for row in rows:
        b=loss(row[0][0][0])
        a,c,d=row[r][0]
        vals=(int(changed(a,c) or changed(a,d)),rel(a,b),max(rel(t,b) for t in (a,c,d)),loss(a),int(a[3]!='?' and a[0]<=50000))
        sums=[x+y for x,y in zip(sums,vals)]
    assert scores[r]==sums
assert choices==tuple(min(ids,key=lambda r:tuple(scores[r][k] for k in order)) for order in [(1,),(3,),(2,),(0,2)])
print('fixed scores and winners:',choices)
# An integer holds one row of 482 40-bit costs. Each column total fits
# below 128*(1e9+4e6), so neither addition nor subtraction crosses lanes.
assert n*1004000000<1<<40
def pack(xs): return int.from_bytes(b''.join(v.to_bytes(5,'little') for v in xs),'little')
def winner(x):
    data=x.to_bytes(5*len(ids),'little')
    return min((int.from_bytes(data[i:i+5],'little'),r) for i,r in zip(range(0,len(data),5),ids))
ledger=[[] for _ in range(3)]
for row in rows:
    for dest,x in zip(ledger,zip(*(objective(row[r][0]) for r in ids))):
        dest.append(pack(x))
totals=list(map(sum,ledger))
measure=[0,0,0,1,2]
results=[[] for _ in range(5)]
for mode,m in enumerate(measure):
    v,r=winner(totals[m])
    results[mode].append((v,0,0,r,r,0))
memo={}
for p in range(228):
    keys=[key(row,p) for row in src]
    altered=[key(row,p) for row in twins]
    for t in sorted(set(keys)):
        chosen=tuple(i for i,v in enumerate(keys) if v<=t)
        if not 8<=len(chosen)<=n-8: continue
        flips=sum((x<=t)!=(y<=t) for x,y in zip(keys,altered))
        modes=[2] if p>=216 else ([0] if flips else [0,1,3,4])
        for mode in modes:
            m=measure[mode]
            if (m,chosen) not in memo:
                subset=sum(ledger[m][i] for i in chosen)
                left,a=winner(subset)
                right,b=winner(totals[m]-subset)
                memo[m,chosen]=(left+right,a,b)
            value,a,b=memo[m,chosen]
            results[mode].append((value,p,t,a,b,flips))
for mode,entries in enumerate(results):
    best=min(entries,key=lambda x:x[0])
    assert best==printed[mode],(mode,best,printed[mode])
    v,p,t,a,b,flips=best
    selected=[a if key(x,p)<=t else b for x in src]
    trial=[row[r][0] for r,row in zip(selected,rows)]
    cf=[row[a if key(x,p)<=t else b][0][1] for row,x in zip(rows,twins)]
    totals3=tuple(sum(map(fare,col)) for col in zip(*trial))
    diff=tuple(sum(changed(x[0],x[j]) for x in trial) for j in (1,2))
    union=sum(changed(x[0],x[1]) or changed(x[0],x[2]) for x in trial)
    print('gate',mode,'best',best,'contenders',len(entries),'ties',sum(e[0]==v for e in entries),
          'cost per same-arm variant',totals3,'edited routed cost',sum(map(fare,cf)),
          'original-vs-(twin,rename) shocks',diff,'union',union)
# Independently count refinement comparisons. All destination labels are
# singleton observables. Compare to earlier rows in index order, stopping at
# first mismatch within a row or the first equivalent row.
def refinement(line):
    n,m,*values=map(int,line.split())
    labels=set(values[-n:])
    groups=[i if i in labels else -1 for i in range(n)]
    reads=0
    while True:
        new=[]
        for i in range(n):
            for j in range(i):
                if groups[i]!=groups[j]: continue
                for z in range(0,n*m,n):
                    reads+=2
                    if groups[values[z+i]]!=groups[values[z+j]]: break
                else:
                    new.append(new[j])
                    break
            else:
                new.append(i)
        if len(set(new))==len(set(groups)): return reads
        groups=new
charged=sum(refinement(line)+(4*x[0]+y[0])*x[1] for line,x,y in zip(raw,src,twins))
assert charged==course[2]
print('editing and certificate reads',charged,'all training reads',charged+searches+obs)
assert [basis(w) for w in renamed]==src
if len(argv)>3:
    from subprocess import check_output
    inputs=''.join(line+'\n' for batch in [raw,edits,renamed] for line in batch)
    for mode in range(5):
        val,p,t,a,b,flips=printed[mode]
        result=check_output([argv[3],*map(str,[p,t,a,b,2000000])],input=inputs,text=True).splitlines()
        assert len(result)==3*n
        for j,line in enumerate(result):
            r,word,cost,tries,calls,trace=line.split()
            variant,i=divmod(j,n)
            expected=a if key((src,twins,src)[variant][i],p)<=t else b
            assert int(r)==expected
            assert rows[i][expected][0][variant]==(int(cost),int(tries),int(calls),word)
    print('frozen deployment trials matching training costs, searches and answers',5*3*n)
print('PASS')
