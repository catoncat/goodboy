"""Fixed questions, interpolate with Hamming nearest samples and break ties by vote."""
from random import Random
def learn(ask,emit):
    order=Random(75391).sample(range(256),96);obs=[]
    for x in order:
        obs.append((x,ask(x)))
        if len(obs) not in (24,48,96):continue
        def value(a):
            counts=[0]*4;d=9
            for x,y in obs:
                k=(x^a).bit_count()
                if k<d:counts=[0]*4;d=k
                if k==d:counts[y]+=1
            return counts.index(max(counts))
        emit(bytes(map(value,range(256))),False,'nearest measured settings')
