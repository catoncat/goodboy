"""Compile candidates in separate directories. Give them only the public samples."""
import csv, hashlib, os, resource, subprocess as sp, sys, tempfile, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
E=ROOT/'evidence/native43'
def checked(cmd,**kw):
    return sp.run(cmd,check=True,stdout=sp.PIPE,**kw).stdout
def build(d,src):
    cpp=src.suffix=='.cpp'
    exe=d/'solve'
    checked(['c++' if cpp else 'cc','-std=c++17' if cpp else '-std=c11','-O3',src,'-lm','-o',exe])
    return exe
def batch(d,stage):
    if stage=='first':
        sets=[('exams',range(101,117)),('outside',range(201,213)),('imagine',range(301,365))]
    elif stage=='second':
        sets=[('course',range(1,101)),('imagine',range(401,465))]
    elif stage=='dev':
        sets=[('imagine',range(1,65))]
    else:
        return [('program',int(p.stem),p.read_bytes()) for p in sorted(Path(stage).glob('*.txt'))]
    tasks=[]
    for name,ids in sets:
        src=HERE/(name+'.c')
        checked(['cc','-O2','-std=c11',src,'-o',d/name])
        for i in ids:
            args=[str(i),str(849221+i)]
            if name=='imagine':
                if stage=='first':args=[E/'growth/memory/100/grow.db',str(924815+i-300)]
                if stage=='second':args=[E/'dream/memory/dream/grow.db',str(578329+i-400)]
                if stage=='dev':args=[E/'guide/pilot.db',str(12061+i)]
            raw=checked([d/name,*args])
            assert len(raw.splitlines())==128
            tasks.append((name,i,raw))
    return tasks
def main():
    stage,report,*sources=sys.argv[1:]
    with tempfile.TemporaryDirectory() as t,open(report,'x') as f:
        d=Path(t)
        tasks=batch(d,stage)
        public=b''.join(b''.join(raw.splitlines(True)[:12]) for _,_,raw in tasks)
        digest=hashlib.sha256(public).hexdigest()
        print(stage,len(tasks),digest,flush=True)
        if stage in ('dev','first'):
            assert digest==(E/'guide'/('dev.sha256' if stage=='dev' else 'batch.sha256')).read_text().split()[0]
        judge=d/'judge'
        checked(['cc','-std=c11','-O2',HERE/'judge.c','-o',judge])
        w=csv.writer(f,lineterminator='\n')
        w.writerow('source,bank,id,result,prefix,attempts,counterexample'.split(','))
        for src in map(Path,sources):
            name=src.parent.name
            exe=build(d,src)
            work=d/'work';work.mkdir(exist_ok=True)
            def execute():
                return checked([exe],input=public,cwd=work,timeout=35,env={'PATH':'/usr/bin:/bin','LC_ALL':'C'})
            out=execute()
            before=resource.getrusage(resource.RUSAGE_CHILDREN)
            runs=3;start=time.perf_counter()
            for _ in range(runs):
                if execute()!=out: raise AssertionError(f'nonrepeatable predictions in {name}')
            wall=(time.perf_counter()-start)/runs
            after=resource.getrusage(resource.RUSAGE_CHILDREN)
            cpu=(after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)/runs
            lines=out.decode('ascii').splitlines()
            if len(lines)!=len(tasks):raise AssertionError((name,len(lines)))
            totals={'none':0,'pass':0,'wrong':0,'invalid':0}
            for (bank,i,raw),line in zip(tasks,lines):
                expr,tries=line.split()
                assert tries.isdigit()
                status='none';example=''
                if expr!='?':
                    r=sp.run([judge,expr],input=raw,stdout=sp.PIPE)
                    status={0:'pass',1:'wrong'}.get(r.returncode,'invalid')
                    if r.returncode:example=r.stdout.decode().strip()
                totals[status]+=1
                w.writerow([name,bank,i,status,expr,tries,example])
            f.flush()
            print(name,totals,round(cpu*1e6/len(tasks),2),'cpu_us',round(wall*1e6/len(tasks),2),'wall_us',
                  src.stat().st_size,'source_bytes',hashlib.sha256(src.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__': main()
