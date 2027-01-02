"""A ruler can itself be a repeatable experiment. Do not require axes to commute."""
def discover(origin,signals,buttons,probe,budget,version=3):
    seen={};log=[];pred={};base={};removed=set()
    def ask(s,b):
        if (s,b) not in seen:
            if len(seen)>=budget:return None
            seen[s,b]=probe(s,b)
        return seen[s,b]
    for b in buttons:ask(origin,b)
    def library():
        # Keep executable words. Two words already identical on every
        # possible starting symbol confer no additional discrimination.
        start=tuple(signals);record={start:()};cursor=[start]
        for image in cursor:
            for b in base:
                z=tuple(base[b][x] for x in image)
                if z in record:continue
                record[z]=record[image]+(b,);cursor.append(z)
                if len(record)>=512:return record
        return record
    def compatible(b,words):
        evidence=[(i,seen[x,b]) for i,x in enumerate(signals) if (x,b) in seen]
        return [r for r in words if all(r[i]==y for i,y in evidence)]
    # Spend on measuring a button if the current language cannot imitate it.
    while True:
        words=library()
        need=[b for b in buttons if b not in base and not compatible(b,words)]
        if not need:break
        b=need[0]
        if sum((s,b) not in seen for s in signals)>budget-len(seen):break
        base[b]={x:ask(x,b) for x in signals}
        log.append(('chosen',b,len(words)))
    candidates={b:compatible(b,words) for b in buttons if b not in base}
    # Try to refute the most ambiguous or least tested hypothesis.
    checks={b:0 for b in candidates}
    while len(seen)<budget:
        choices=[]
        for b,models in candidates.items():
            if not models:continue
            best=0;test=None
            for i,s in enumerate(signals):
                if (s,b) in seen:continue
                counts={}
                for m in models:counts[m[i]]=1+counts.get(m[i],0)
                ambiguity=len(models)**2-sum(c*c for c in counts.values())
                # Break ties using a witness outside the root's orbit if possible.
                priority=(ambiguity+1)*(1+sum(z[s]!=s for z in base.values()))
                if priority>best:test=s;best=priority
            if test is not None:choices.append((checks[b],-best,b,test))
        if not choices:break
        _,_,b,test=min(choices,key=lambda item:item[:2])
        checks[b]+=1
        old=candidates[b];value=ask(test,b);candidates[b]=compatible(b,old)
        if len(candidates[b])!=len(old):log.append(('refine',b,test,len(old),len(candidates[b])))
    for b,models in candidates.items():
        if not models or not checks[b]:continue
        # A word is also a program for the unseen outputs. Abstain on disagreement.
        for j,s in enumerate(signals):
            if all(m[j]==models[0][j] for m in models):pred[s,b]=models[0][j]
        log.append(('survivors',b,len(models),''.join(str(buttons.index(a)) for a in words[models[0]])))
    # Behavioral coordinates are the buttons that reach a label from the anchor.
    at=signals.index(origin);names={}
    for image,w in words.items():names.setdefault(image[at],tuple(buttons.index(a) for a in w))
    return seen,pred,names,[],log
