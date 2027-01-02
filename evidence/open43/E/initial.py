"""V0: shortest consistent switch list, fixed random design."""
from random import Random
def learn(ask,emit):
    xs=list(range(256))
    Random(723).shuffle(xs)
    seen={}
    for i,x in enumerate(xs[:96],1):
        seen[x]=ask(x)
        if i in (24,48,96):
            for m in sorted(xs,key=int.bit_count):
                tab={}
                for a,b in seen.items():
                    if tab.setdefault(a&m,b)!=b:
                        break
                else:
                    break
            mode=max(range(4),key=list(seen.values()).count)
            emit(bytes(tab.get(a&m,mode) for a in range(256)),
                 len(tab)==1<<m.bit_count() and i>=3*len(tab),
                 '保留与观测不冲突的最小开关集合 %02x，同组异值即推翻。'%m)
