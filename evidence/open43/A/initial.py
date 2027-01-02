"""Baseline: the smallest consistent set of input wires."""
from random import Random
def learn(ask,emit):
    order=list(range(256))
    Random(9137).shuffle(order)
    seen={}
    masks=sorted(range(256),key=int.bit_count)
    for n,x in enumerate(order[:96],1):
        seen[x]=ask(x)
        if n not in (24,48,96): continue
        for m in masks:
            groups={}
            for a,y in seen.items():
                if groups.setdefault(a&m,y)!=y: break
            else: break
        def guess(x):
            z=x&m
            if z in groups: return groups[z]
            return groups[min(groups,key=lambda a:(a^z).bit_count())]
        table=bytes(map(guess,range(256)))
        use=len(groups)==1<<m.bit_count() and n>=3*len(groups)
        emit(table,use,"Minimal support %02x. Any differing repeat within a class refutes it."%m)
