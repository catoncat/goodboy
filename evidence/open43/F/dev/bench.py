import random, time, sys, resource, importlib
sys.path.insert(0,"outputs")
start=time.process_time()
p=importlib.import_module(sys.argv[1])
print("import",time.process_time()-start)
def cases(seed):
 r=random.Random(seed)
 a,b,c,d,e,f,g,h=r.sample([1<<i for i in range(8)],8)
 u,v=r.sample(range(1,256),2)
 z=r.randrange(256)
 q=r.sample(range(4),4)
 def w(x):return x.bit_count()
 def bits(x):return sum(bool(x&j)<<i for i,j in enumerate((a,b,c,d,e,f,g,h)))
 def t(n):return [r.randrange(4) for _ in range(n)]
 for k in (2,3,4,5,6):
  s=t(1<<k)
  yield 'lut'+str(k),lambda x:s[bits(x)&(len(s)-1)]
 yield 'mux',lambda x: (bits(x)>>(2+(bits(x)&3)))&1
 yield 'case',lambda x: ((x&b>0)+2*(x&c>0) if x&a else (x&d>0)+2*(x&e>0))
 yield 'andor',lambda x: int(x&a>0 and x&b>0 or x&c>0 and x&d>0)+2*int(x&e>0 or x&f>0 and x&g>0)
 yield 'lin',lambda x:(w(x&u)%2)+2*(w(x&v)%2)
 yield 'quad',lambda x: (w((x&(x>>1))&u)%2)+2*(w(x&v)%2)
 yield 'prod',lambda x: (w(x&u)%2)*(w(x&v)%2)
 s=t(8)
 yield 'xor3',lambda x:s[(w(x&u)%2)+2*(w(x&v)%2)+4*(w(x&z)%2)]
 yield 'sum',lambda x:w(x)%4
 yield 'maskw',lambda x:w((x^z)&u)%4
 s=t(9)
 yield 'rad',lambda x:s[w(x^z)]
 yield 'thr',lambda x:int(w(x^z)>=4)
 yield 'thr2',lambda x:min(3,w(x^z)//2)
 yield 'runs',lambda x:w(x&(x>>1))%4
 yield 'cmp',lambda x: int((x>>4)>(x&15))
 yield 'mod',lambda x:(x%7)%4
 s=t(11)
 yield 'per',lambda x:s[x%11]
 yield 'step',lambda x:int(x>z)
 yield 'add',lambda x:((x+z)>>5)&3
 yield 'rare',lambda x:int((x&u)==(z&u))
 yield 'fault',lambda x: (w(x&u)%2)^int(x==z)
 yield 'const',lambda x:2
 s=t(256)
 yield 'noise',lambda x:s[x]
forrun={}
ts=[]
for seed in range(int(sys.argv[2])):
 for name,fn in cases(seed+int(sys.argv[3] if len(sys.argv)>3 else 17)):
  truth=bytes(fn(x) for x in range(256))
  seen=set(); out=[]
  def ask(x):
   assert type(x)==int and x in range(256) and x not in seen and len(seen)<(24,48,96)[len(out)]
   seen.add(x)
   return truth[x]
  def emit(t,use,n):
   assert len(seen)==(24,48,96)[len(out)] and type(t)==bytes and len(t)==256 and max(t)<4 and all(t[x]==truth[x] for x in seen) and type(use)==bool and type(n)==str and len(n)<=180
   err=sum(a!=b for a,b in zip(t,truth))
   out.append((err==0,1-err/(256-len(seen)),(1 if err==0 else -4)*use,use))
   if len(sys.argv)>4 and name in sys.argv[4:]:print(seed,name,len(seen),err,use,n)
  t0=time.process_time()
  p.learn(ask,emit)
  ts.append(time.process_time()-t0)
  assert len(out)==3
  forrun.setdefault(name,[]).append(out)
def show(k,li):
 print('%7s'%k,*['%3d %3d %4d %3d'%tuple(round(100*sum(s[i][j] for s in li)/len(li)) for j in range(4)) for i in range(3)])
for k,v in forrun.items():show(k,v)
show('ALL',sum(forrun.values(),[]))
print('ms',round(1000*sum(ts)/len(ts),3),'max',round(1000*max(ts),3),'cpu',round(time.process_time()-start,3),'rss',resource.getrusage(0).ru_maxrss)
