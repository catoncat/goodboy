from bench import *
def extra(seed,count):
    r=Random(seed)
    for i in range(count):
        a,b,c,d,e=[r.randrange(1,256) for _ in range(5)]
        u,v,w,t,h,j,k,l=r.sample([1<<j for j in range(8)],8)
        f=int.bit_count
        yield "near",bytes(((x&a).bit_count()%2+2*(x&b).bit_count()%4)^(x==c) for x in R)
        yield "pair",bytes(int(f((x^a)&b)>=f(b)//2+1)+2*int(f((x^c)&d)>=f(d)//2+1) for x in R)
        yield "cmp",bytes(int((x&15)>=(x>>4))+2*(f(x&a)%2) for x in R)
        yield "mod3",bytes((f(x&a)+2*f(x&b))%3 for x in R)
        yield "bands",bytes((x^a)//64 if (x^a)<180 else 3 for x in R)
        yield "sparse",bytes(1 if x&(u|w)==u and x&t else 2 if x&(v|h)==h and x&k else 0 for x in R)
        yield "halves",bytes((f(x&15)+3*f(x>>4))%4 for x in R)
        yield "jagged",bytes(((x*a+b)>>(3+i%4))&3 for x in R)
        yield "weight_step",bytes(min(3,max(0,f(x^a)-2)) for x in R)
        yield "xorand",bytes((f(x&a)&1)^(int(x&u and x&v>0))|((f(x&b)&1)<<1) for x in R)
        yield "cyclic",bytes((f(x&((x>>1)|(x<<7)))+int(x&c==c))%4 for x in R)
        yield "poly3",bytes((f(x&a)&1)*(f(x&b)&1)*(f(x&c)&1)+2*(f(x&d)&1)*(f(x&e)&1) for x in R)
def test():
    data={}; dt=[]
    for name,truth in extra(813,4):
        cost,rows=run(truth)
        data.setdefault(name,[]).append(rows); dt.append(cost)
    for name,rows in data.items():print(name,stats(rows))
    print("STRESS",len(dt),stats(sum(data.values(),[])),sum(dt))
test()
