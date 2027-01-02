from pathlib import Path
import sys,collections
def evalone(s,x,y):
 st=[]
 for c in s[::-1]:
  if c in 'xy01':st.append(x if c=='x' else y if c=='y' else int(c))
  elif c=='a': st[-1]=abs(st[-1])
  else:
   a=st.pop();b=st.pop()
   st.append(a+b if c=='+' else a-b if c=='-' else a*b if c=='*' else max(a,b) if c=='m' else min(a,b))
 assert len(st)==1
 return st[0]
def run(d,n,detail=False):
 lines=Path(d+'.txt').read_text().splitlines()
 ans=Path('work/'+d+'.'+n).read_text().splitlines()
 assert len(lines)==len(ans)*128
 c=collections.Counter();t=0; passed=set()
 for i,row in enumerate(ans):
  s,w,*_=row.split();t+=int(w);assert len(s)<=95 and 0<=int(w)<=16000
  lab='?' if s=='?' else 'ok'
  if s!='?':
   for j in range(128):
    x,y,z=map(int,lines[128*i+j].split())
    if evalone(s,x,y)!=z:assert j>=12;lab='bad';break
  c[lab]+=1
  if lab=='ok':passed.add(i+1)
  elif detail:print(d,i+1,s, ' '.join(l.split()[2] for l in lines[128*i:128*i+12]))
 print(d,n,dict(c),t,round(t/len(ans),1))
 return passed
if __name__=='__main__':
 for d in ['course','dev','new']:
  for n in sys.argv[1:]:run(d,n,True)
