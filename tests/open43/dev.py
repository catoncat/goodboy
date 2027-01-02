"""Locally authored counterexamples. Not used as unseen tests."""
import random
def cases():
    rng=random.Random(1207);tasks=[]
    for i in range(8):
        a,b,c,d,e=[rng.randrange(1,256) for _ in range(5)]
        def par(x):return x.bit_count()&1
        def table(label,f):tasks.append((label,bytes(f(x) for x in range(256))))
        table('parity',lambda x:par(x&a)+2*par(x&b))
        values=rng.choices(range(4),k=256)
        table('quotient',lambda x:values[sum(par(x&m)<<j for j,m in enumerate((a,b,c,d,e)))])
        for s in (3,5,6,7):
            mask=sum(1<<j for j in rng.sample(range(8),s))
            table('subset'+str(s),lambda x:values[x&mask])
        table('weight',lambda x:(x^a).bit_count()%4)
        table('deceptive',lambda x:(x&1)^int(x==b))
        table('threshold',lambda x:int((x^a).bit_count()>=4))
        table('gate',lambda x:par(x&b) if x&(1<<i) else par(x&c))
        table('random',lambda x:values[x])
    return tasks
