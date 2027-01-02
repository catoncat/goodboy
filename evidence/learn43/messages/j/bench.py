from pathlib import Path
import sys,subprocess,time,collections
from statistics import mean
def judge(s,task):
    if s=='?':return '?'
    assert len(s)<96
    for line in task:
        x,y,z=map(int,line.split()); a=[]
        for c in reversed(s):
            if c in 'xy01': a.append({'x':x,'y':y,'0':0,'1':1}[c])
            elif c=='a': a[-1]=abs(a[-1])
            else:
                l=a.pop();r=a.pop()
                a.append(l+r if c=='+' else l-r if c=='-' else l*r if c=='*' else max(l,r) if c=='m' else min(l,r))
            assert -2**63<=a[-1]<2**63
        assert len(a)==1
        if a[0]!=z:return 'bad'
    return 'ok'
def run(which,data,prefix):
    tasks=[]
    for f in data:
        lines=Path(f+'.txt').read_text().splitlines(True)
        tasks.extend((f,str(i//128+1),lines[i:i+128]) for i in range(0,len(lines),128))
    q=''.join(''.join(t[:12]) for _,_,t in tasks)
    for name in which:
        cmd=['./strong','start.db'] if name=='strong' else ['./rx',name+'.bin']
        start=time.monotonic()
        with open(prefix+name+'.trace','w') as tr:
            results=subprocess.run(cmd,text=True,input=q,stdout=subprocess.PIPE,stderr=tr,check=True).stdout.splitlines()
        dt=time.monotonic()-start;assert len(tasks)==len(results)
        with open(prefix+name+'.tsv','w') as out:
            for f in data:
                stat=collections.Counter(); w=[]
                for (k,n,t),line in zip(tasks,results):
                    if f!=k: continue
                    term,cost,*rest=line.split(); assert int(cost)<=16000
                    status=judge(term,t);stat[status]+=1;w.append(int(cost))
                    print(k,n,status,cost,term,sep='\t',file=out)
                print(name,f,dict(stat),sum(w),round(mean(w),1),'all wall',round(dt,3),flush=True)
if __name__=='__main__':run(sys.argv[2:],['course','dev','new'],sys.argv[1])
