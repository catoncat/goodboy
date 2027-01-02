import sys, time, random, resource
sys.path.insert(0,'outputs')
t=time.process_time()
pol=__import__(sys.argv[1])
print('import',round(time.process_time()-t,4))
R=random.Random(int(sys.argv[2]) if len(sys.argv)>2 else 7)
bc=int.bit_count
stats={}; times=[]
def test(tag,fn):
    truth=bytes(map(fn,range(256)))
    seen=set(); out=[]
    def ask(x):
        assert type(x)==int and 0<=x<256 and x not in seen
        seen.add(x);return truth[x]
    def emit(tab,use,note):
        assert type(tab)==bytes and len(tab)==256 and max(tab)<4 and type(use)==bool and isinstance(note,str) and len(note)<=180
        assert len(seen)==[24,48,96][len(out)] and all(tab[x]==truth[x] for x in seen)
        e=sum(a!=b for a,b in zip(tab,truth));out.append((e,use,note))
    t=time.process_time();pol.learn(ask,emit);times.append(time.process_time()-t)
    assert len(seen)==96 and len(out)==3
    stats.setdefault(tag,[]).append(out)
    if '--detail' in sys.argv:print(tag,' '.join(str(e)+('+' if use else '-')+note for e,use,note in out))
def mask(k):return sum(R.sample([1<<i for i in range(8)],k))
def rnd():return R.randrange(256)
def lab(n):return [R.randrange(4) for _ in range(n)]
for rep in range(int(sys.argv[3]) if len(sys.argv)>3 else 2):
    a,b,c,d,e,f,g,h=R.sample([1<<i for i in range(8)],8)
    p,q,z=rnd(),rnd(),rnd()
    for k in (2,3,4,5,6):
        m=mask(k);vals=lab(256);test('J'+str(k),lambda x:vals[x&m])
    test('XOR',lambda x: (bc(x&p)&1)+2*(bc(x&q)&1))
    test('ORxor',lambda x: (bc(x&p)&1)*2+(bc(x&q)&1)*1 if bc(x&p)&1 else 0)
    vals=lab(9)
    test('count',lambda x:vals[bc(x^p)])
    m=mask(6)
    test('thresh',lambda x:3*(bc((x^p)&m)>=4))
    test('sum',lambda x:(bc(x&p)+2*bc(x&q)+bc(x&z))%4)
    test('mod3',lambda x:(bc(x&p)+2*bc(x&q))%3)
    test('mux',lambda x:(int(bool(x & (b if x&a else c)))+2*int(bool(x&(d if x&e else f)))))
    test('pairs',lambda x: (bool(x&a)*bool(x&b) ^ bool(x&c)*bool(x&d)) + 2*(bool(x&e)*bool(x&f)^bool(x&g)*bool(x&h)))
    test('tree',lambda x:3 if x&a else 2 if x&b and x&c else int(bool(x&d or (x&e and x&f))))
    test('quad',lambda x:(bc(x & (x>>1) & p)%2)+2*(bc(x & (x>>2)&q)%2))
    test('rare',lambda x: int((x&m)==(p&m)))
    test('flip',lambda x: (bc(x&q)%2)^int(x==z))
    test('range',lambda x: int(x<q)+2*int(x>p))
    test('weight',lambda x: int(2*bc(x&p)-bc(x&q)+bc(x&z)>=4))
    t=lab(256);test('noise',lambda x:t[x])
def report(k,v):
    info=[]
    for j,n in enumerate((24,48,96)):
        e=[w[j][0] for w in v];a=[w[j][0] for w in v if w[j][1]]
        info.append('%d %.1f %d/%d %d'%(e.count(0),100*(1-sum(e)/len(e)/(256-n)),a.count(0),len(a),5*a.count(0)-4*len(a)))
    print(k,len(v),' | '.join(info))
for tag,v in stats.items():report(tag,v)
report('TOTAL',sum(stats.values(),[]));print('cpu avg/max ms,total s,rss',round(1000*sum(times)/len(times),3),round(1000*max(times),3),round(sum(times),3),resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
