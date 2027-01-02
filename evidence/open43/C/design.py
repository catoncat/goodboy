import random,math,time
r=random.Random(42)
a=r.sample(range(256),24)
ms=[m for m in range(256) if 3<=m.bit_count()<=5]
def score(a):
 s=0
 for m in ms:
    t={x&m for x in a}
    s+=len(t)*[0,0,0,10,4,1][m.bit_count()]
 return s
best=score(a)
for i in range(3200):
 b=a.copy();j=r.randrange(24);b[j]=r.randrange(256)
 if b[j] in a:continue
 v=score(b)
 if v>=best or r.random()<math.exp((v-best)/(12*(1-i/3200))):a=b;best=v
print(a,best)
for k in (2,3,4,5,6):
 print(k,sum(len({x&m for x in a}) for m in range(256) if m.bit_count()==k)/math.comb(8,k))
print(time.process_time())
