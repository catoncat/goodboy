"""Smallest consistent projection with no bound on the number of switches."""
from random import Random
def learn(ask,emit):
    order=Random(75391).sample(range(256),96);obs=[]
    for x in order:
        obs.append((x,ask(x)))
        if len(obs) not in (24,48,96):continue
        for m in sorted(range(256),key=int.bit_count):
            t={}
            if all(t.setdefault(x&m,y)==y for x,y in obs):break
        a=bytes(t.get(x&m,0) for x in range(256))
        emit(a,len(t)==1<<m.bit_count(),'projection '+str(m))
