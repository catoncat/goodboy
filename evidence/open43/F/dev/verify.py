# Run in outputs, python3 -B dev/verify.py policy 4 301
import sys,time,resource,random
sys.path.insert(0,'.')
start=time.process_time()
p=__import__(sys.argv[1])
print('import',time.process_time()-start)
data=[]
for f in ['bench','hard']:
 ns={'random':random}
 code=open('dev/'+f+'.py').read()
 exec(code[code.index('def cases'):code.index('forrun={}')],ns)
 for seed in range(int(sys.argv[3]),int(sys.argv[3])+int(sys.argv[2])):
  for name,fun in ns['cases'](seed):
   data.append((f,seed,name,bytes(fun(x) for x in range(256))))
def test(t):
 seen=set();q=[];a=[]
 def ask(x):
  assert type(x)==int and 0<=x<=255 and x not in seen and len(q)<(24,48,96)[len(a)]
  seen.add(x);q.append(x)
  return t[x]
 def emit(pred,use,n):
  assert len(q)==(24,48,96)[len(a)]
  assert type(pred)==bytes and len(pred)==256 and max(pred)<=3 and all(pred[i]==t[i] for i in q)
  assert type(use)==bool and type(n)==str and len(n)<=180
  a.append((pred,use,n))
 t0=time.process_time()
 p.learn(ask,emit)
 dt=time.process_time()-t0
 assert len(q)==96 and len(a)==3
 return q,a,dt
rows=[];first=[]
for j,(suite,seed,name,t) in enumerate(data):
 q,a,dt=test(t)
 if j<5:first.append((q,a))
 err=[sum(x!=y for x,y in zip(t,pred)) for pred,_,_ in a]
 use=[int(u) for _,u,_ in a]
 rows.append((suite,dt,err,use))
 print(suite,seed,name,'us',round(dt*1e6),'errors',*err,'use',*use)
for j,(q,a) in enumerate(first):
 assert (q,a)==test(data[j][-1])[:2]
for suite in ['bench','hard','all']:
 r=[z for z in rows if z[0]==suite or suite=='all']
 print(suite,'N',len(r),'avgMS',sum(z[1] for z in r)*1000/len(r),'maxMS',max(z[1] for z in r)*1000)
 for j,n in enumerate([24,48,96]):
  ok=sum(z[2][j]==0 for z in r)
  acc=1-sum(z[2][j] for z in r)/(len(r)*(256-n))
  yes=sum(z[3][j] for z in r);bad=sum(z[3][j] and z[2][j]>0 for z in r)
  print(n,'exact',ok,'unseen',round(acc,5),'accept',yes,'wrong',bad,'score',yes-5*bad,'mean',round((yes-5*bad)/len(r),5))
print('CPU',time.process_time()-start,'RSS',resource.getrusage(0).ru_maxrss)
