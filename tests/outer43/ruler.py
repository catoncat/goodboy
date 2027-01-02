"""Only equality, optional interventions and membership on opaque reading tokens.
The discovery language is generated walks and their transport relations.
"""
def discover(origin,signals,buttons,probe,budget,version=2):
    seen={};log=[]
    def ask(x,b):
        k=x,b
        if k not in seen:
            if len(seen)>=budget:return None
            seen[k]=probe(x,b)
        return seen[k]
    seeds={b:ask(origin,b) for b in buttons}
    # A position initially has no coordinates. Add a generator only when the
    # currently available walks cannot reach one of the measured neighbors.
    names={origin:()};axes=[];returns=[];units=[]
    def norm(v):
        digits=list(v)
        for j in reversed(range(len(digits))):
            turns,digits[j]=divmod(digits[j],returns[j][0])
            for k,z in enumerate(returns[j][1]):digits[k]+=turns*z
        return tuple(digits)
    def add(u,v):return norm(tuple(a+b for a,b in zip(u,v)))
    def diff(u,v):return norm(tuple(a-b for a,b in zip(u,v)))
    for b in buttons:
        if len(names)==len(signals):break
        if seeds[b] in names:continue
        # Follow the whole known patch one step. A return to that patch
        # proposes a carry into old coordinates. Test it at every old point.
        old=list(names);layer=old;layers=[layer];occupied=set(layer)
        while True:
            if sum((x,b) not in seen for x in layer)>budget-len(seen):break
            nxt=[ask(x,b) for x in layer]
            if len(set(nxt))!=len(nxt):
                log.append(('collapse',b,layer[0],nxt[0]));break
            if nxt[0] in names:
                carry=names[nxt[0]]
                if not all(y in names and names[y]==add(names[x],carry) for x,y in zip(old,nxt)):
                    log.append(('nonuniform return',b,layer[0],nxt[0]));break
                names={v:names[x]+(j,) for j,patch in enumerate(layers) for v,x in zip(patch,old)}
                returns.append((len(layers),carry));axes.append(b);units.append(seeds[b])
                log.append(('closed',b,len(layers),carry));break
            if occupied.intersection(nxt):
                log.append(('partial return',b,layer[0],nxt[0]));break
            occupied.update(nxt);layers.append(nxt);layer=nxt
        if version==1:break
    lookup={v:s for s,v in names.items()}
    rules={};predict={}
    for b in buttons:
        if seeds[b] not in names:continue
        bias=names[seeds[b]];points=[(u,names[u]) for u in names]
        if version==1:
            predict.update({(s,b):lookup[add(v,bias)] for s,v in points})
            continue
        # Try transport by a constant word, then test where a local unit
        # actually goes. Fit a replacement that moves each axis differently.
        delta=[names[u] for u in units]
        for i,u in enumerate(units):
            actual=ask(u,b)
            if actual is None:continue
            if actual not in names:delta=None;break
            d=diff(names[actual],bias)
            if d!=delta[i]:
                log.append(('broken translation',b,u,lookup[add(names[u],bias)],actual))
                delta[i]=d
        if delta is None:continue
        def apply(v):
            t=bias
            for j,n in enumerate(v):
                for _ in range(n):t=add(t,delta[j])
            return lookup[t]
        proposed={s:apply(v) for s,v in points}
        rules[b]=proposed
    # Disperse challenges across buttons. Contradiction removes a whole rule.
    if version==2:
        for s in reversed(list(names)):
            if len(seen)>=budget:break
            for b in list(rules):
                if (s,b) in seen:continue
                if len(seen)>=budget:break
                if ask(s,b)!=rules[b][s]:
                    log.append(('failed challenge',b,s,rules[b][s],seen[s,b]))
                    del rules[b]
        for b,prop in rules.items():
            if all(prop[x]==y for (x,k),y in seen.items() if k==b and x in prop):
                predict.update({(s,b):v for s,v in prop.items()})
    return seen,predict,names,returns,log
