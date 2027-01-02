from itertools import combinations
BITS=tuple(1<<i for i in range(8))
def _masks(d):
    return tuple(map(sum,combinations(BITS,d)))
M2,M3,M4=map(_masks,(2,3,4))
SUB={m:tuple(x for x in range(256) if x&m==x) for m in range(256)}
ALL=(1<<70)-1
EQ=tuple(sum(1<<i for i,m in enumerate(M4) if not m&x) for x in range(256))
SUPER={m:EQ[0] & sum(1<<i for i,k in enumerate(M4) if k&m==m) for m in M2+M3}
BASE=(0,197,139,22,45,91,183,110,220,184,113,226,255,58,116,233,210,164,72,145,35,71,142,29)
from math import comb
def _pairs(m,xs):
    # Balanced codes up to complementation. Each prefix group must
    # fit into the available, distinct completed column codes.
    avail=[]
    for a in SUB[m]:
        r=[x for x in xs if x&m==a]
        k=len(r)
        if k>=6:continue
        if not k:
            avail.extend(a|b for b in SUB[255^m])
            continue
        groups={}
        for b in BITS:
            if b&m:continue
            c=sum(1<<i for i,z in enumerate(r) if (z^r[0])&b)
            groups[c]=groups.get(c,0)|b
        choices=[0]
        for c,g in groups.items():
            t=3-c.bit_count()
            lo=g.bit_count()-(comb(5-k,t) if 0<=t<=5-k else 0)
            hi=comb(5-k,t-1) if 1<=t<=6-k else 0
            choices=[u|v for v in SUB[g] if lo<=v.bit_count()<=hi for u in choices]
        avail.extend(v^r[0] for v in choices if v^r[0] not in r)
    return avail
def _triple(m,xs,left):
    pools=[];cost=0
    for k in SUB[m]:
        r=[x for x in xs if x&m==k]
        if not r:
            cost+=2;pools.append((k,0,0))
        else:
            diff=0
            for x in r[1:]:diff|=x^r[0]
            need=255^m^diff
            if need:
                cost+=1;pools.append((k,need,r[0]^need))
    if cost>left:return []
    return [x for k,need,t in pools for y in SUB[255^m] if ((x:=y|k)^t)&need==0]
def probe(ask):
    xs=[];seen=set();ys=[];votes=[0]*4
    pred=[[0]*256 for _ in range(4)]
    live=ALL
    locked=0
    for i in range(24):
        n=live.bit_count()
        if n==1:
            m=M4[live.bit_length()-1]
            done={x&m for x in xs}
            for x in SUB[m]:
                if x not in done and i<24:ask(x);i+=1
            return
        if i<10 or max(votes)==i:
            x=BASE[i]
        else:
            pool=None
            if locked and (live&SUPER[locked]!=SUPER[locked] or len({(x&locked,y) for x,y in zip(xs,ys)})!=len({x&locked for x in xs})):locked=0
            if not locked:
                small=[m for m in M2 if live&SUPER[m]==SUPER[m] and all((x^z)&m or y==w for j,(x,y) in enumerate(zip(xs,ys)) for z,w in zip(xs[:j],ys[:j]))]
                if len(small)>=5:
                    for b in BITS:
                        if len({(x&b,y) for x,y in zip(xs,ys)})==2:
                            pool=[x for x in BASE if x not in seen];small=[];break
                if small:locked=small[0]
            if locked:
                pool=_pairs(locked,xs)
                if not pool:locked=0
            if pool is None or not pool:
                tri=[m for m in M3 if live&SUPER[m]==SUPER[m] and len({(x&m,y) for x,y in zip(xs,ys)})==len({x&m for x in xs})]
                if len(tri)==1:
                    pool=_triple(tri[0],xs,24-i)
            if not pool:pool=range(256)
            h0,h1,h2,h3=pred
            v0,v1,v2,v3=votes
            best=-1e20
            weight=0.25 if i<17 else 0.37
            for a in pool:
                if a in seen:continue
                c0=(h0[a]&live).bit_count();c1=(h1[a]&live).bit_count()
                c2=(h2[a]&live).bit_count();c3=(h3[a]&live).bit_count()
                s=c0+c1+c2+c3
                miss=n-s
                gain=s*n-(c0*c0+c1*c1+c2*c2+c3*c3)-miss*(c0*v0+c1*v1+c2*v2+c3*v3)/i
                score=gain+weight*miss*n
                if score>best:best=score;x=a
        y=ask(x)
        seen.add(x);xs.append(x);ys.append(y);votes[y]+=1
        for j,h in enumerate(pred):
            if j!=y:live&=~h[x]
        row=pred[y]
        for z in range(256):row[z]|=EQ[x^z]
