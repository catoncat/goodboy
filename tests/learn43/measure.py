"""A verdict protocol with fresh snapshots. No solution sent to the student."""
from banks import *
import time, resource, os, json, statistics, argparse, random
from collections import Counter
ENV={k:v for k,v in os.environ.items() if not k.startswith('GOODBOY_')}
def compile_policy(lab,dst,header,flags=()):
    args=['cc','-std=c11','-O3',lab/'driver.c','-DSTRATEGY="'+str(header.resolve())+'"','-I',T,*flags,'-lm','-o',dst]
    sp.run(args,check=True)
def signature(s):
    return hashlib.sha256(s.read_bytes()).hexdigest()
def cpu():
    t=resource.getrusage(resource.RUSAGE_CHILDREN)
    return t.ru_utime+t.ru_stime
def run(lib,out,exe,rows,db=None,save=None,label='run',env=ENV):
    start=cpu();wall=time.perf_counter()
    with sp.Popen([exe,db or '-',*([save] if save else [])],stdin=sp.PIPE,stdout=sp.PIPE,text=True,env=env,cwd=exe.parent) as p:
        results=[]
        try:
            for g,i,q,truth in rows:
                p.stdin.write(q);p.stdin.flush()
                term,tries,us=p.stdout.readline().split()
                status,counter=check(lib,term,truth)
                assert 0<=int(tries)<=16000
                results.append((label,g,i,status,term,int(tries),int(us),counter))
                if save:
                    p.stdin.write(str(int(status=='pass'))+'\n');p.stdin.flush()
            p.stdin.close()
            assert p.wait(timeout=10)==0 and p.stdout.read()==''
        finally:
            if p.poll() is None:p.kill()
    elapsed=round((time.perf_counter()-wall)*1e3,3)
    elapsed_cpu=round((cpu()-start)*1e3,3)
    if out:
        with (out/'measure.csv').open('a') as f:
            csv.writer(f,lineterminator='\n').writerow([label,elapsed_cpu,elapsed,sum(a[5] for a in results),sum(a[6] for a in results),save.stat().st_size if save else 0])
        with (out/'detail.csv').open('a') as f:csv.writer(f,lineterminator='\n').writerows(results)
    return results
def summary(rows):
    c=Counter(a[3] for a in rows)
    return [c['pass'],c['wrong']+c['invalid'],c['none'],sum(a[5] for a in rows),sum(a[6] for a in rows)]
def train(lib,out,exe,course,stages,env=ENV):
    start=0;db=None;hist=[]
    for k in stages:
        if k==0:continue
        dest=out/f'{k}.db'
        hist+=run(lib,out,exe,course[start:k],db,dest,'train',env)
        db=dest;start=k
    return hist
def table(out):
    out.mkdir(parents=True,exist_ok=False)
    (out/'detail.csv').write_text('snapshot,group,id,status,expression,tries,cpu_us,counterexample\n')
    (out/'measure.csv').write_text('snapshot,process_cpu_ms,wall_with_judge_ms,tries,query_cpu_us,saved_bytes\n')
def evaluate(root,split,out,header,flags=(),offset=0,order=0,stages=(0,10,50,100),recheck=False,env=ENV):
    lab=root/'arena'
    table(out)
    exe=out/'trial'
    compile_policy(lab,exe,header,flags)
    lib=oracle(out)
    course=original(lib,lab)
    if order:random.Random(order).shuffle(course)
    tests=exam(lib,root/f'bank{split}.csv',offset)
    train_rows=train(lib,out,exe,course,stages,env)
    stat={'train':summary(train_rows)}
    for k in stages:
        db=out/f'{k}.db' if k else None
        r=run(lib,out,exe,tests,db,label=k,env=env)
        stat[k]=[summary(r)]+[summary([a for a in r if a[1]==g])[:2] for g in ['G','H']]
        if recheck:
            rev=run(lib,None,exe,tests[::-1],db,label=k,env=env)[::-1]
            assert [v[:6] for v in r]==[v[:6] for v in rev]
        if not k: cold=r
        elif stages[0]==0:
            gained=sum(a[3]!='pass' and b[3]=='pass' for a,b in zip(cold,r))
            lost=sum(a[3]=='pass' and b[3]!='pass' for a,b in zip(cold,r))
            stat[k].append([gained,lost])
    (out/'stats.json').write_text(json.dumps(stat,indent=1)+'\n')
    print(out.name,stat,flush=True)
    return stat
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    parser.add_argument('split',type=int)
    parser.add_argument('name')
    parser.add_argument('header',type=Path)
    parser.add_argument('--define',action='append',default=[])
    parser.add_argument('--offset',type=int,default=0)
    parser.add_argument('--order',type=int,default=0)
    parser.add_argument('--ends',action='store_true')
    parser.add_argument('--check',action='store_true')
    a=parser.parse_args()
    root=a.root.resolve()
    evaluate(root,a.split,root/a.name,a.header,['-D'+d for d in a.define],a.offset,a.order,(0,100) if a.ends else (0,10,50,100),a.check)
