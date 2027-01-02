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
 yield 'mix',lambda x:w(x&u)%2+2*int(w(x&v)>=2)
 yield 'lohi',lambda x:(w(x&15)+2*w(x>>4))%4
 yield 'split',lambda x:((x%3)==0)+2*(w(x^z)>4)
 yield 'switch',lambda x:((x&(a+b))>0)+2*int(w((x^z)&u)==2)
 yield 'hybrid',lambda x: (w(x&u)%2)^((x&a>0) and (x&b>0))^((x&c>0) and (x&d>0))
 yield 'anyrun',lambda x: int(bool(x&(x>>1)))+2*int(bool(x&(x>>2)))
 yield 'gray',lambda x:(w(x^(x>>1))%4)
 yield 'trib',lambda x: ((x&a>0)*(x&b>0)*(x&c>0))^((x&d>0)*(x&e>0)*(x&f>0))
 yield 'mult',lambda x:((x*13+17)>>4)&3
 yield 'abs',lambda x:min(3,abs((x&15)-(x>>4)))
 yield 'swap',lambda x:q[(w((x^(x>>4))&15))%4]
 yield 'lookup',lambda x:(x>>((x>>5)&7))&1
 yield 'needle',lambda x: int(x==z)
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
