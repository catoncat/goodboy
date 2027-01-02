from random import Random
r=Random(23879)
R=list(range(256))
r.shuffle(R)
ms=[m for m in R if m.bit_count()==4]
seen=[set() for m in ms]
basis=[0]*256
def reduce(x):
    a=sum(1<<m for m in range(256) if x&m==m and m.bit_count()<=2)
    while a and basis[a.bit_length()-1]: a^=basis[a.bit_length()-1]
    return a
order=[]
for i in range(40):
    x=max(R,key=lambda x:(bool(reduce(x)),sum(x&m not in s for m,s in zip(ms,seen)), -abs(4-x.bit_count()))) if i>=2 else i*255
    v=reduce(x)
    if v:basis[v.bit_length()-1]=v
    for m,s in zip(ms,seen):s.add(x&m)
    R.remove(x);order.append(x)
    if i in [15,19,23,31,39]: print(i+1,sum(len(s) for s in seen)/70,min(map(len,seen)))
print(order)
