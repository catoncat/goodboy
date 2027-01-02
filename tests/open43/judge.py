"""An independent judge for open-world discovery. Solver processes see point replies only."""
from pathlib import Path
from collections import Counter
import csv,gzip,hashlib,io,json,random,resource,runpy,subprocess as sp,sys,tempfile,time
T=Path(__file__).resolve().parent
R=T.parents[1];E=R/'evidence/open43';BUILD=R/'build'
STAGES=(24,48,96)
BY_SIZE=sorted(range(256),key=int.bit_count)
def minimal(obs):
    for m in BY_SIZE:
        d={}
        for x,y in obs:
            if d.setdefault(x&m,y)!=y:break
        else:return m
    raise AssertionError('inconsistent readings')
def support(t):
    return sum(1<<i for i in range(8) if any(v!=t[x^(1<<i)] for x,v in enumerate(t)))
def cpu():
    z=resource.getrusage(resource.RUSAGE_CHILDREN);return z.ru_utime+z.ru_stime
def take(p):
    line=p.stdout.readline()
    if not line:raise RuntimeError('policy exited')
    return line.rstrip('\r\n')
def ask(p,t,line,obs):
    x=int(line)
    assert 0<=x<256 and x not in dict(obs)
    obs.append((x,t[x]));p.stdin.write(str(t[x])+'\n');p.stdin.flush()
def interact(p,t,start='?'):
    p.stdin.write(start+'\n');p.stdin.flush()
    obs=[];reports=[]
    for k in STAGES:
        while len(obs)<k:ask(p,t,take(p),obs)
        fields=take(p).split(' ',3)
        assert fields[0]=='=' and fields[1] in ('0','1')
        a=bytes(map(int,fields[2]));assert len(a)==256 and max(a)<=3 and all(a[x]==y for x,y in obs)
        reports.append((a,int(fields[1]),fields[3] if len(fields)==4 else ''))
    assert take(p)=='.'
    return obs,reports
def legacy(p,t,start):
    p.stdin.write('?\n');p.stdin.flush()
    obs=[]
    while True:
        v=take(p)
        if v.startswith('= '):break
        ask(p,t,v,obs);assert len(obs)<=24
    if v[2:] in ('?','!'):return obs,None,v[2:]
    _,m,data=v.split();m=int(m)
    table=dict(zip((u for u in range(256) if u&m==u),map(int,data)))
    a=bytes(table[x&m] for x in range(256))
    assert all(a[x]==y for x,y in obs)
    return obs,a,'table'
def launch(cmd,tasks,start='?',reader=interact):
    out=[]
    with tempfile.TemporaryDirectory() as cwd:
        b=cpu();w=time.monotonic()
        with sp.Popen(cmd,cwd=cwd,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','PYTHONIOENCODING':'utf-8'},
                      text=True,encoding='utf-8',stdin=sp.PIPE,stdout=sp.PIPE) as p:
            for _,t in tasks:out.append(reader(p,t,start))
            p.stdin.close();assert p.wait(timeout=5)==0 and not p.stdout.read()
        return out,round((cpu()-b)*1000,3),round((time.monotonic()-w)*1000,3)
def pw(path):return [sys.executable,'-IBSu',T/'worker.py',Path(path).resolve()]
def collect(source):
    tasks=[]
    for name in source:
        data=runpy.run_path(str(E/name/'author.py'))['tasks']()
        assert len(data)==len(set(t for _,t in data))==96
        assert sorted(Counter(k for k,_ in data).values())==[24]*4
        assert all(len(t)==256 and max(t)<=3 for _,t in data)
        assert sum(support(t).bit_count()>4 for _,t in data)>=60
        tasks.extend((name+'_'+k,bytes(t)) for k,t in data)
    return tasks
def evaluate(dest,tasks,solvers,old=True):
    dest.mkdir()
    actual=[support(t) for _,t in tasks]
    (dest/'exam.txt').write_text(''.join(k+' '+''.join(map(str,t))+'\n' for k,t in tasks))
    with (dest/'cost.csv').open('w') as g,(dest/'summary.csv').open('w') as f,gzip.GzipFile(filename=str(dest/'trace.csv.gz'),mode='wb',mtime=0) as data,io.TextIOWrapper(data) as h:
        w=csv.writer(f,lineterminator='\n');c=csv.writer(g,lineterminator='\n');z=csv.writer(h,lineterminator='\n')
        w.writerow('method step n exact hidden_ok hidden_total adopted_ok adopted_bad score refuted fixed lower_gt4'.split())
        c.writerow('method cpu_ms wall_ms'.split())
        z.writerow('method task family actual step lower predicted exact errors use refute_at position forecast read points readings proposal note'.split())
        for name,(cmd,start) in solvers.items():
            traces,dt,wall=launch(cmd,tasks,start)
            c.writerow([name,dt,wall]);g.flush()
            sums=[Counter() for _ in STAGES]
            for i,((label,t),(history,reports)) in enumerate(zip(tasks,traces)):
                assert len(history)==len(set(x for x,_ in history))==96
                prev=None;k0=0
                for j,(k,(guess,use,note)) in enumerate(zip(STAGES,reports)):
                    obs=history[:k]
                    low=minimal(obs);pred=support(guess)
                    assert low.bit_count()<=min(pred.bit_count(),actual[i].bit_count())
                    err=sum(a!=b for a,b in zip(t,guess));exact=int(err==0)
                    witness=next(([r+1,x,prev[x],y] for r,(x,y) in enumerate(history[k0:k],k0) if prev is not None and y!=prev[x]),[0,-1,-1,-1])
                    z.writerow([name,i,label,actual[i],k,low,pred,exact,err,use,*witness,bytes(x for x,y in obs).hex(),''.join(str(y) for x,y in obs),''.join(map(str,guess)),note])
                    ref=int(witness[0]>0)
                    sums[j].update(n=1,exact=exact,hidden_ok=256-k-err,hidden_total=256-k,adopted_ok=use*exact,adopted_bad=use*(1-exact),score=use*(5*exact-4),refuted=ref,fixed=ref*exact,lower_gt4=int(low.bit_count()>4))
                    prev=guess;k0=k
            for k,s in zip(STAGES,sums):w.writerow([name,k,*s.values()])
            print(name,dt,[(s['exact'],round(s['hidden_ok']/s['hidden_total'],3),s['adopted_ok'],s['adopted_bad']) for s in sums],flush=True);f.flush()
        if old:
            traces,b,wall=launch([BUILD/'goodboy-instrument'],tasks,reader=legacy)
            c.writerow(['legacy',b,wall])
            with (dest/'legacy.csv').open('w') as ff:
                a=csv.writer(ff,lineterminator='\n');a.writerow('task family actual verdict settings readings'.split())
                for i,((k,t),(obs,guess,status)) in enumerate(zip(tasks,traces)):
                    verdict=('pass' if guess==t else 'wrong') if status=='table' else status
                    a.writerow([i,k,actual[i],verdict,bytes(x for x,y in obs).hex(),''.join(str(y) for x,y in obs)])
if __name__=='__main__':raise SystemExit('Use replay.sh or trial.py')
