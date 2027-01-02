"""Adaptive identification of 4-juntas on eight binary inputs."""
# All 70 projections of this folded design contain all 16 cells.
_DESIGN = (0,255,58,197,116,139,210,45,233,22,164,91,145,110,35,220,72,183,71,184,142,113,29,226)
# Tail replacements preserving all pair extensions for each 2-bit support.
_PAIRS = {
    3: (183, 71, 184, 142, 89, 53, 226),
    5: (159, 71, 170, 142, 113, 53, 240),
    6: (215, 39, 184, 142, 113, 29, 226),
    9: (113, 231, 154, 172, 23, 29, 226),
    10: (102, 135, 153, 142, 113, 60, 243),
    12: (39, 215, 184, 142, 113, 29, 226),
    17: (245, 71, 184, 170, 51, 29, 198),
    18: (183, 71, 184, 142, 53, 89, 226),
    20: (183, 207, 48, 6, 249, 29, 226),
    24: (51, 195, 184, 142, 245, 29, 102),
    33: (119, 77, 184, 142, 177, 23, 226),
    34: (243, 71, 177, 142, 120, 29, 166),
    36: (183, 5, 184, 95, 226, 142, 113),
    40: (226, 71, 184, 142, 119, 29, 177),
    48: (243, 198, 57, 15, 180, 29, 226),
    65: (183, 71, 170, 156, 113, 29, 226),
    66: (166, 99, 184, 159, 113, 29, 198),
    68: (135, 71, 184, 156, 99, 63, 240),
    72: (183, 231, 190, 136, 113, 29, 66),
    80: (156, 198, 57, 142, 113, 183, 99),
    96: (183, 71, 184, 15, 113, 156, 226),
    129: (183, 65, 142, 232, 23, 125, 178),
    130: (190, 71, 184, 163, 85, 57, 198),
    132: (183, 95, 184, 142, 113, 5, 226),
    136: (183, 71, 172, 154, 113, 29, 226),
    144: (187, 71, 180, 142, 113, 29, 226),
    160: (246, 29, 163, 142, 113, 71, 184),
    192: (156, 99, 178, 175, 85, 29, 226),
}
_M = tuple(m for m in range(256) if m.bit_count()==4)
_ALL = (1<<70)-1
_COLL = tuple(sum(1<<i for i,m in enumerate(_M) if not d&m) for d in range(256))
_EXT = {s:sum(1<<i for i,m in enumerate(_M) if s&m==s) for s in range(256) if s.bit_count()==3}
_B = tuple(tuple(_COLL[x^q] for x in range(256)) for q in range(256))
def _fits(s,obs):
    d={}
    return all(d.setdefault(x&s,y)==y for x,y in obs)

def probe(ask):
    """Select at most 24 different configurations. All state is per call."""
    obs=[]
    seen=set()
    hist=[0]*4
    cand=_ALL
    table=[[0]*256 for _ in range(4)]
    pairs=list(_PAIRS)
    triples=list(_EXT)
    for t in range(24):
        if t<8 or max(hist)==t:
            q=_DESIGN[t]
        else:
            if pairs:
                pairs=[s for s in pairs if _fits(s,obs)]
            if pairs:
                q=_DESIGN[t] if t<17 or len(pairs)>1 else _PAIRS[pairs[0]][t-17]
            elif cand.bit_count()==1:
                m=_M[cand.bit_length()-1]
                have={x&m for x,y in obs}
                for v in range(256):
                    if v&m==v and v not in have:
                        if t==24: return
                        ask(v)
                        t+=1
                return
            else:
                triples=[s for s in triples if cand&_EXT[s]==_EXT[s] and _fits(s,obs)]
                q=_choose(t,obs,seen,cand,table,hist,triples)
        y=ask(q)
        for x,z in obs:
            if z!=y: cand &= ~_COLL[q^x]
        obs.append((q,y))
        seen.add(q)
        hist[y]+=1
        a=table[y]
        for x,b in enumerate(_B[q]): a[x]|=b

def _choose(t,obs,seen,cand,table,hist,triples):
    # Remove inconsistent support guesses only through real observations.
    # A fully observed triple predicts every reading. Try to combine each
    # missing extension cell with a contradiction of some outside model.
    if len(triples)==1:
        s=triples[0]
        ys={x&s:y for x,y in obs}
        if len(ys)==8:
            return _triple(s,ys,obs,seen,table,cand,t)
    # Group candidates by the number of distinct 4-bit cells already seen.
    counts={}
    live=cand
    while live:
        bit=live&-live
        live-=bit
        m=_M[bit.bit_length()-1]
        n=len({x&m for x,y in obs})
        counts[n]=counts.get(n,0)|bit
    # Candidate models with more repeated observations need fewer assumptions.
    nmin=min(counts)
    likely=counts[nmin]
    near=likely|counts.get(nmin+1,0)
    # Eight duplicates exhaust the budget for this support.
    urgent=counts.get(t-8,0)
    favored=0
    if triples:
        for s in triples: favored|=_EXT[s]
    else:
        favored=likely
    # Sparse and parity hypotheses guide queries but never remove rivals.
    if not triples and sum(bool(h) for h in hist)==2:
        main=hist.index(max(hist))
        other=[x for x,y in obs if y!=main]
        matches=cand
        for x in other[1:]:
            matches&=_COLL[x^other[0]]
        if matches.bit_count()==1:
            m=_M[matches.bit_length()-1]
            signal=next(y for x,y in obs if y!=main)
            return _target(m,matches,obs,seen,table,cand,t,
                           lambda x: signal if (x^other[0])&m==0 else main)
        y0=obs[0][1]
        y1=next(y for x,y in obs if y!=y0)
        parity=[]
        bits=cand
        while bits:
            bit=bits&-bits
            bits-=bit
            m=_M[bit.bit_length()-1]
            if all(((x&m).bit_count()&1)==(y!=y0) for x,y in obs):
                parity.append((m,bit))
        if len(parity)==1:
            m,bit=parity[0]
            return _target(m,bit,obs,seen,table,cand,t,
                           lambda x: y1 if (x&m).bit_count()&1 else y0)
    k=cand.bit_count()
    f=favored.bit_count()
    g=near.bit_count()
    u=urgent.bit_count()
    # Each three-bit cell needs both polarities of every other bit.
    # Empty cells need two rows, partially covered cells need one.
    bonus=[0.0]*256
    plans=[]
    for s in triples:
        need={}
        base={}
        for x,y in obs:
            j=x&s
            need[j]=need.get(j,255^s)&~(x^base.setdefault(j,x))
        moves=16-2*len(need)+sum(bool(b) for b in need.values())
        if moves+t>24:continue
        plans.append((s,need,base,24-t-moves))
    for s,need,base,slack in plans:
        inc=(3.8 if slack==0 else 1.6 if slack==1 else 0.8)/len(plans)
        for x in range(256):
            j=x&s
            if j not in need or (need[j] and (x^base[j])&need[j]==need[j]):
                bonus[x]+=inc
    a,b,c,d=table
    best=-1e30
    major=hist.index(max(hist))
    p=1.0 if max(hist)>=t-2 else 0.48 if max(hist)*3>=2*t else 0.0
    active=[tab for i,tab in enumerate(table) if hist[i]]
    for x in range(256):
        if x in seen: continue
        known=(a[x]|b[x]|c[x]|d[x])&cand
        nk=known.bit_count()
        nf=(known&favored).bit_count()
        ng=(known&near).bit_count()
        nu=(known&urgent).bit_count()

        # Expected eliminated supports under a mixture of simple and broad models.
        total=0
        for tab in active:
            z=tab[x]&cand
            if z:
                total+=z.bit_count()*(z.bit_count()/k+2*(z&favored).bit_count()/f+(z&near).bit_count()/g)
        new=4-(nk/k+2*nf/f+ng/g)
        risk=total+new*((1-p)*nk/max(2,len(active))+p*(table[major][x]&cand).bit_count())
        score=bonus[x]+(4*nk-risk)/k - 0.22*(4-new) - (2.8*nu/u if u else 0)
        if score>best:
            best=score
            q=x
    return q

def _triple(s,ys,obs,seen,table,cand,t):
    own=_EXT[s]
    rivals=cand^own
    need={}
    base={}
    for x,y in obs:
        j=x&s
        need[j]=need.get(j,255^s)&~(x^base.setdefault(j,x))
    slack=24-t-sum(bool(b) for b in need.values())
    best=-1e10
    a,b,c,d=table
    for x in range(256):
        if x in seen: continue
        j=x&s
        z=table[ys[j]][x]
        cut=((a[x]|b[x]|c[x]|d[x])&rivals&~z).bit_count()
        progress=(x^base[j])&need[j]
        finish=bool(need[j] and progress==need[j])
        score=(80 if slack<=0 else 1.2)*finish+cut+0.04*progress.bit_count()
        if score>best:
            best=score
            q=x
    return q

def _target(m,bit,obs,seen,table,cand,t,predict):
    slack=8-t+len({x&m for x,y in obs})
    best=-1e10
    a,b,c,d=table
    for x in range(256):
        if x in seen: continue
        known=(a[x]|b[x]|c[x]|d[x])&cand
        cut=(known&~table[predict(x)][x]).bit_count()
        score=cut+(80 if slack<=0 else 1.1)*(not known&bit)
        if score>best:
            best=score
            q=x
    return q
