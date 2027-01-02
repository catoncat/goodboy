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
