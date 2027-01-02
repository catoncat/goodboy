# First experiment: minimum sufficient coordinate sets.
_ORDER = sorted(range(256), key=int.bit_count)
def learn(ask,emit):
    obs={}
    for i in range(96):
        if i==0 or i in (12,18,21,24,32,40,48,64,80,95):
            fit=[]
            for m in _ORDER:
                if fit and m.bit_count()>fit[0][0].bit_count(): break
                d={}
                for x,y in obs.items():
                    k=x&m
                    if d.setdefault(k,y)!=y:break
                else:fit.append((m,d))
            best=max(fit,key=lambda p:len(p[1]))
        if i < 17:
            x=[0,255,165,90,51,204,15,240,105,150,195,60,86,187,18,135,125][i]
        else:
            x=max((x for x in range(256) if x not in obs),key=lambda x:(sum((x&m) not in d for m,d in fit[:10]), (x*149+i*97)%257))
        obs[x]=ask(x)
        for m,d in fit:d[x&m]=obs[x]
        if i in (23,47,95):
            fit=[]
            for m in _ORDER:
                if fit and m.bit_count()>fit[0][0].bit_count():break
                d={}
                for x,y in obs.items():
                    if d.setdefault(x&m,y)!=y:break
                else:fit.append((m,d))
            m,d=max(fit,key=lambda p:len(p[1]))
            emit(bytes(d.get(x&m,0) for x in range(256)),len(d)==2**m.bit_count() and len(fit)==1,'最小投影 '+str(m))
