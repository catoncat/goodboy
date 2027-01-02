"""A single hidden exception to an apparent one-switch rule. Exhaust the whole finite family."""
from judge import *
import gzip,io

def instruments():
    for m in MASKS:
        for j in range(8):
            if (m>>j)&1:
                for z in range(256):
                    if z&m==z:yield m,j,z,bytes(2 if x&m==z else (x>>j)&1 for x in range(256))

def compare(d,student):
    d.mkdir()
    plans=[runpy.run_path(str(D/a/'initial.py'))['ROWS'] for a in ('AA','AB')]
    assert set(plans[0])==set(plans[1])
    xs=plans[0]
    assert len(set(xs))==24 and all(len({x&m for x in xs})==16 for m in MASKS)
    exam=truthset()
    extra=[[(x,t[x]) for x in xs] for _,t in exam]
    raw=list(instruments())
    assert len(set(t for _,_,_,t in raw))==4480
    assert not set(t for _,_,_,t in raw)&(prior()|{t for _,t in exam})
    tasks=[('new',t) for _,_,_,t in raw]
    with (d/'cutoffs.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow('method task earliest issued'.split())
        def cutoff(a,i,obs):
            if witness(obs)[1] is not None:w.writerow((a,i,'-',len(obs)));return
            b=len(obs)
            while b>16 and witness(obs[:b-1])[1] is None:b-=1
            w.writerow((a,i,b,len(obs)))
        for i,obs in enumerate(extra):cutoff('folded',i,obs)
        for row in csv.DictReader((D/'final/routes.csv').open()):
            if row['method'] in ('AA','AB','combined'):
                obs=list(zip(bytes.fromhex(row['points']),map(int,row['readings'])))
                cutoff(row['method'],int(row['task']),obs)
    with (d/'summary.csv').open('w') as f,(d/'cost.csv').open('w') as clocks,gzip.GzipFile(filename=str(d/'traces.csv.gz'),mode='wb',mtime=0) as data,io.TextIOWrapper(data) as out:
        w=csv.writer(f,lineterminator='\n');w.writerow('method earliest_exception tasks unique'.split())
        h=csv.writer(out,lineterminator='\n');h.writerow('method mask usual setting first_exception unique points'.split())
        b=csv.writer(clocks,lineterminator='\n');b.writerow('method cpu_ms wall_ms queries'.split())
        for a in ('folded','combined','AA','AB'):
            if a in ('AA','AB'):
                results,cpu,wall=runprog([sys.executable,'-IBS',T/'worker.py',D/a/'policy.py'],tasks)
            else:
                conf='0'+bytes(xs).hex() if a=='folded' else '7'
                results,cpu,wall=runprog([student],tasks,[conf]*len(tasks))
            b.writerow((a,cpu,wall,sum(len(o) for o,r in results)));clocks.flush()
            totals=Counter();passed=Counter()
            for (m,j,z,t),(obs,rule) in zip(raw,results):
                status=validate(obs,t,rule) if rule is not None else check(t,obs)
                first=next((i+1 for i,(x,y) in enumerate(obs) if y==2),0)
                assert status in ('unique','ambiguous') and (first or status=='ambiguous')
                totals[first]+=1;passed[first]+=status=='unique'
                h.writerow([a,m,j,z,first,int(status=='unique'),bytes(x for x,y in obs).hex()])
            for i in sorted(totals):w.writerow([a,i,totals[i],passed[i]])
            print(a,sum(passed.values()),sum(totals.values()),'unseen',totals[0],cpu,flush=True)
if __name__=='__main__':compare(Path(sys.argv[1]),Path(sys.argv[2]).resolve())
