import sys
sys.path.insert(0,'.')
from dev import *
import types
def test(tag,s,n=75,seed=1001):
    pol=types.ModuleType(tag)
    exec(s,pol.__dict__)
    start=time.process_time();res={};t=0
    for kind,f in cases(n,seed):
        xs=[];ys=[]
        def ask(x):
            assert type(x) is int and 0<=x<=255 and x not in xs and len(xs)<24
            xs.append(x);y=f[x];ys.append(y);return y
        pol.probe(ask)
        ok=judge(xs,ys)
        res[kind]=res.get(kind,0)+1-ok
    print(tag,'fail',sum(res.values()),list(res.values()),'cpu',round(time.process_time()-start,3),flush=True)
if __name__=='__main__':
    s=open('experiments/v2.py').read()
    print('const one two three tr_s tr_x four bool rare1 rare2 rare3 xor major mux skew')
    for k,w,h in [(10,.25,.37),(8,.25,.37),(11,.25,.37),(12,.25,.37),(10,.17,.48),(10,.33,.55),(10,.22,.50),(10,.31,.37)]:
        test(str((k,w,h)),s.replace('i<10',f'i<{k}').replace('0.25 if i<17 else 0.37',f'{w} if i<17 else {h}'),60)
