import time,random,sys,resource
from pathlib import Path
sys.path.insert(0,'outputs')
begin=time.process_time()
module=__import__(sys.argv[1])
print('import_ms',round((time.process_time()-begin)*1000,3))
def suite(seed):
    R=random.Random(seed)
    for k in (0,2,3,4,5,6,7):
        m=sum(1<<i for i in R.sample(range(8),k))
        a=[R.randrange(4) for i in range(256)]
        yield 'lut'+str(k),bytes(a[x&m] for x in range(256))
    def emit(name,f):
        return name,bytes(f(x) for x in range(256))
    def w(x): return x.bit_count()
    def p(x): return w(x)&1
    def r(): return R.randrange(256)
    def mask(k): return sum(1<<i for i in R.sample(range(8),k))
    a,b,c,d,e,f,g,h=R.sample([1<<i for i in range(8)],8)
    j,k,l,q,u,v=r(),r(),r(),r(),r(),r()
    yield emit('affine',lambda x:p(x&j)+2*p(x&k)^u%4)
    yield emit('paritylut',lambda x: [2,0,1,1,0,3,3,2][p(x&j)+2*p(x&k)+4*p(x&l)])
    yield emit('subspace',lambda x: 3*int((p(x&j),p(x&k),p(x&l))==(1,1,0)))
    yield emit('sum',lambda x:(w(x&j)+2*w(x&k)+3*w(x&l)+u)%4)
    yield emit('weight',lambda x: w(x^j)%4)
    z=[R.randrange(4) for i in range(9)]
    yield emit('shells',lambda x:z[w(x^k)])
    yield emit('mshells',lambda x:z[w((x^j)&mask0)] ) if (mask0:=mask(6)) else None
    yield emit('clamp',lambda x:min(3,w(x^k)//2))
    yield emit('threshold',lambda x: 2*int(w((x^u)&(255-a-b))>=3)+int(w(x&j)>=3))
    yield emit('dual',lambda x:2*int(w((x^u)&(255-a-b))>=3)+p(x&k))
    yield emit('mux',lambda x:(int(bool(x&[a,b,c,d][bool(x&e)+2*bool(x&f)])))+2*int(bool(x&g)))
    yield emit('tree',lambda x:(0 if x&b else 2 if x&c else 1) if x&a else (3 if x&d else 1 if x&e else 0))
    yield emit('priority',lambda x: next((i%4 for i,m in enumerate((a,b,c,d,e,f,g,h)) if x&m),1))
    yield emit('clauses',lambda x: int((x&(a|b)==a) or (x&(c|d)==c))+2*int((x&(e|f|g)==g) or (x&(b|h)==h)))
    yield emit('products',lambda x: (p(x&j)*p(x&k))^p(x&l)^((p(x&q)*p(x&v))<<1))
    yield emit('quad',lambda x: int(x&(a|b)==a)^int(x&(d|e)==e)^p(x&k)^2*int(x&(g|h)==h))
    yield emit('cubic',lambda x: p(x&j)^int((x^u)&(a|b|c)==0)^2*int(x&(d|f|g)==0))
    yield emit('compare',lambda x: int((x>>4)>(x&15))+2*int((x>>4)==(x&15)))
    yield emit('intervals',lambda x: sum(x>t for t in sorted((j,k,l))))
    yield emit('mod',lambda x:(x%(3+seed%5))%4)
    yield emit('arith',lambda x:((x*(j|1)+k)>>5)&3)
    yield emit('twotables',lambda x: R0[x&(a|c|e|g)]^R1[x&(b|d|f|h)]) if (R0:=[R.randrange(4) for _ in range(256)]) and (R1:=[R.randrange(4) for _ in range(256)]) else None
    yield emit('rare',lambda x:(x&a!=0)+2*int((x^j)&(255-b)==0))
    yield emit('spike',lambda x:3*int(x==j))
    yield emit('noise',lambda x:R.randrange(4))
def run(target):
    seen={}
    out=[]
    def ask(x):
        assert type(x)==int and 0<=x<=255 and x not in seen and len(seen)<96 and (len(seen) not in (24,48) or len(out)==(1 if len(seen)==24 else 2))
        seen[x]=target[x]
        return target[x]
    def emit(tab,use,note):
        assert len(seen)==(24,48,96)[len(out)] and type(tab)==bytes and len(tab)==256 and max(tab)<=3 and all(tab[x]==y for x,y in seen.items())
        assert type(use)==bool and type(note)==str and 0<len(note)<=180
        diff=sum(a!=b for a,b in zip(tab,target))
        out.append((int(diff==0),1-diff/(256-len(seen)),(1 if not diff else -4)*int(use),int(use),diff,note,tuple(seen)))
    module.learn(ask,emit)
    assert len(out)==3 and len(seen)==96
    return out
if __name__=='__main__':
    beg=time.process_time()
    rows=[]
    for seed in range(int(sys.argv[2]),int(sys.argv[2])+int(sys.argv[3])):
        for name,target in suite(seed):
            t=time.process_time()
            o=run(target)
            rows.append((name,o,(time.process_time()-t)*1000))
            if len(sys.argv)>4:
                print(seed,name,' '.join(str(r[4])+('!' if r[3] else '-') for r in o), round(rows[-1][2],2),*(r[5] for r in o),sep='\t',file=sys.stderr)
    for name in dict.fromkeys([r[0] for r in rows]+['ALL']):
        sel=[r for r in rows if name=='ALL' or name==r[0]]
        def summary(i):
            vals=[sum(r[1][i][j] for r in sel) for j in range(4)]
            return '%3d %5.1f %3d %3d'%(vals[0],100*vals[1]/len(sel),vals[2],vals[3])
        print('%12s %3d'%(name,len(sel)),*(summary(i) for i in range(3)),'%.2f'%(sum(r[2] for r in sel)/len(sel)))
    print('cpu_s',round(time.process_time()-beg,4),'rss',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
