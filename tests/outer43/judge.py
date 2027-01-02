"""Independent author programs run only here. The solver sees query results over a pipe."""
from pathlib import Path
import json, gzip, importlib.util, sys, subprocess as sp, random, csv, time, hashlib, tempfile, os
T=Path(__file__).resolve().parent
E=T.parents[1]/'evidence/outer43'
worlds=[a+str(i) for a in ('S','U') for i in range(3)]
def source(p):
    spec=importlib.util.spec_from_file_location('world',p)
    w=importlib.util.module_from_spec(spec);sys.modules['world']=w;spec.loader.exec_module(w)
    return w.step
def string(s):return ''.join(map(str,s))
def cases(fun,idx):
    rng=random.Random(79170613+8123*idx)
    for i in range(24):
        start=goal=tuple(rng.randrange(7) for _ in range(6))
        for j in range(5+i%6):goal=fun(idx%3,goal,rng.randrange(5))
        yield start,goal
def run(agent,step,idx,mode,db,tasks,charge,log_path):
    start=time.monotonic();answers=[];tr=[];dt=0;probes=0
    with tempfile.TemporaryDirectory() as td:
        p=sp.Popen([sys.executable,'-IBu',T/'worker.py',mode,agent,db],text=True,
                   stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,cwd=td,env={'PATH':'/usr/bin:/bin','LC_ALL':'C'})
        def ask(limit):
            nonlocal probes,dt
            trace=[];tr.append(trace)
            while True:
                line=p.stdout.readline().strip()
                if not line:raise RuntimeError((agent,idx,mode,p.stderr.read()[-800:]))
                if line[0]=='!':
                    dt,payload=json.loads(line[1:])
                    return payload,len(trace)
                assert line[0]=='?' and len(line)==8 and len(trace)<limit,line
                s=tuple(map(int,line[1:7]));a=int(line[-1])
                assert all(x<7 for x in s) and a<5
                v=step(idx%3,s,a)
                assert type(v) is tuple and len(v)==6 and all(type(k) is int and 0<=k<7 for k in v)
                tr[-1].append(line[1:]+string(v));probes+=1
                p.stdin.write(string(v)+'\n');p.stdin.flush()
        try:
            if mode=='discover':
                explain,queries=ask(256)
                answers.append([queries,explain])
            else:
                for i,(s,g) in enumerate(tasks):
                    p.stdin.write(string(s)+' '+string(g)+'\n');p.stdin.flush()
                    path,q=ask(395 if mode=='empty' else 384)
                    pos=s
                    if path is not None:
                        assert len(path)<=16 and all(type(k) is int and 0<=k<5 for k in path)
                        for a in path:pos=step(idx%3,pos,a)
                    status='none' if path is None else 'pass' if pos==g else 'wrong'
                    cutoff=dt+charge>2000000
                    answers.append([i,string(s),string(g),'-' if path is None else string(path),'timeout' if cutoff else status,q,dt+charge])
                    if cutoff:break
            p.stdin.close()
            assert p.wait(timeout=4)==0,(agent,idx,mode,p.stderr.read()[-800:])
            assert not p.stdout.read()
        finally:
            if p.poll() is None:p.kill();p.wait()
    wall=round((time.monotonic()-start)*1000,3)
    if log_path:
        log_path.write_bytes(gzip.compress(('\n'.join(' '.join(q) for q in tr)+'\n').encode(),compresslevel=2,mtime=0))
    return dt,wall,probes,answers
def evaluate(out,keys='PQRT',smoke=False):
    out.mkdir()
    root=out/'memory';root.mkdir()
    archive=out/'trace';archive.mkdir()
    def table(name,header):
        f=(out/name).open('w');w=csv.writer(f,lineterminator='\n');w.writerow(header.split());return w
    cost=table('cost.csv','world strategy mode discovery_queries task_queries total_queries cpu_us elapsed_ms bytes pass wrong none timeout')
    detail=table('routes.csv','world strategy mode task start goal program status queries elapsed_cpu_us')
    info=table('hypotheses.csv','world strategy queries bytes cpu_us wall_ms summary')
    active=worlds if not smoke else worlds[:2]
    envs=[source(E/'authors'/w[0]/'worlds.py') if not smoke else source(T/'practice.py') for w in active]
    for a in ('bfs',*keys):
        agent=T/'breadth.py' if a=='bfs' else E/'agents'/a/'agent.py'
        prior={}
        if a!='bfs':
            for idx,w in enumerate(active):
                db=root/(a+w+'.db');file=archive/(a+w+'-discovery.gz')
                t,wall,q,report=run(agent,envs[idx],idx,'discover',db,[],0,file)
                prior[w]=(db,t,wall,q)
                info.writerow([w,a,q,db.stat().st_size,t,wall,report[0][1]])
        for idx,w in enumerate(active):
            step=envs[idx];tasks=list(cases(step,idx))
            for mode in (['empty'] if a=='bfs' else ['empty','learn','swap']):
                db,t,wall,q=(Path('-'),0,0,0) if mode=='empty' else prior[w if mode=='learn' else active[idx-1]]
                dt,tm,calls,answers=run(agent,step,idx,mode,db,tasks,t,archive/(a+w+'-'+mode+'.gz'))
                while len(answers)<24:
                    i=len(answers);s,g=tasks[i];answers.append([i,string(s),string(g),'-','timeout',0,0])
                detail.writerows([w,a,mode,*r] for r in answers)
                counts=[sum(z[4]==k for z in answers) for k in ('pass','wrong','none','timeout')]
                vals=[w,a,mode,q,calls,calls+q,dt+t,round(wall+tm,3),0 if mode=='empty' else db.stat().st_size,*counts]
                cost.writerow(vals);print(*vals,flush=True)
if __name__=='__main__':
    smoke=len(sys.argv)>2 and sys.argv[2]=='smoke'
    evaluate(Path(sys.argv[1]).resolve(),'' if smoke else 'PQRT',smoke)
