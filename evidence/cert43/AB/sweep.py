from dev import *
import policy
from collections import Counter
def sweep(d,p,rare=False):
    ss=time.process_time()
    cnt=Counter();bad=Counter()
    for m in Ms[d]:
        for j in (range(1<<d) if rare else [0]):
            if rare:pt=subs[m][j]
            t=dict(zip(subs[m],p)) if not rare else {}
            xs=[];ys=[]
            def ask(x):
                assert x not in xs and 0<=x<=255 and len(xs)<24
                xs.append(x);ys.append(int(x&m==pt) if rare else t[x&m]);return ys[-1]
            policy.probe(ask)
            k=ys.index(1)+1 if rare else 0
            cnt[k]+=1
            if not judge(xs,ys):bad[k]+=1
    print(d,str(p)[:12],sum(bad.values()),'fails of',sum(cnt.values()),'cpu',round(time.process_time()-ss,3),sorted(bad.items()),flush=True)
if __name__=='__main__':
    for d in (2,3,4):
        print(d,Counter(len({x&m for x in initial.ROWS[:12]}) for m in Ms[d]))
        sweep(d,[],True);sweep(d,[i.bit_count()%2 for i in range(1<<d)])
