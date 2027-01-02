"""Post-freeze causal checks using the same projection search implementations."""
from pathlib import Path
from subprocess import run
import sys, tempfile, csv, statistics
from v1.evolution import payload, execute, dataset, encode, stress, order, certify
root,out=map(lambda p:Path(p).resolve(),sys.argv[1:])
src=Path(__file__).resolve().parent/'v1'
out.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(root/'tests/experience43'))
from judge import reference

def test(exe):
    folder=root/'tests/experience43'
    courses=list(dataset((folder/'course.txt').read_text()))
    tests=[w for name in ('exam-c','exam-d') for w in dataset((folder/(name+'.txt')).read_text())]
    answers=[reference(encode(t)) for t in tests]
    raw=payload(tests)
    def check(results,limit):
        assert all(r[0] in ('?',expected) and r[1]<=limit for r,expected in zip(results,answers))
        assert len(results)==len(answers)
    with (out/'counterfactual.csv').open('w') as fp:
        wr=csv.writer(fp,lineterminator='\n');wr.writerow('cap code ordinal answer word reads attempts calls'.split())
        for limit in [50_000,2_000_000]:
            codes=[68,84,87,88]
            records={k:execute(exe,raw,k,limit)[0] for k in codes}
            for k,r in records.items():
                check(r,limit)
                for i,a in enumerate(r):wr.writerow([limit,k,i+1,answers[i],*a])
            for k,r in records.items():
                delta=[(i+1) for i,(a,b) in enumerate(zip(records[68],r)) if a[0]!=b[0]]
                print('exam',limit,k,'correct',sum(x[0]!='?' for x in r),'reads',sum(x[1]for x in r),'diff',delta)
    attacks=[stress(w)[0] for w in courses]
    cooked=[p[0] if p else t for p,t in zip(attacks,courses)]
    for p,t,v in zip(attacks,courses,cooked):
        if p: assert certify(t,v)[0]
    for i,(old,new) in enumerate(zip(courses,cooked)):
        assert reference(encode(old))==reference(encode(new))!='?',i
    print('full-map independent optimality checks',len(courses))
    def execute_fixed_order(data,rank):
        raw=[]; paid=[]
        for w,r in zip(data,rank):
            # Absolute order on old constraints, including already satisfied rows.
            n=len(w[-1])
            def key(i):
                if i>=len(r[-1]):return 9999,0,i
                V=[t[i]for t in r[:-1]]
                return -V.count(i),-len(set(V)),i
            seq=sorted(range(n),key=key)
            inv={x:i for i,x in enumerate(seq)};inv[n]=n
            raw.append([[inv[row[x]]for x in seq]for row in w])
            paid.append(len(r[-1])*(len(r)-1))
        results=execute(exe,payload(raw),0,2000000)[0]
        return [(word,cost+p,tries,rounds)for (word,cost,tries,rounds),p in zip(results,paid)]
    with (out/'isolate.csv').open('w')as f:
        wr=csv.writer(f,lineterminator='\n');wr.writerow('graph ranking lesson word reads tries calls'.split())
        for gi,graph in enumerate((courses,cooked)):
            for ri,r in enumerate((courses,cooked)):
                results=execute_fixed_order(graph,r)
                if gi==ri:
                    assert results==execute(exe,payload(graph),68,2000000)[0]
                for i,a in enumerate(results):wr.writerow([gi,ri,i+1,*a])
                print('course graph',gi,'order',ri,'reads',sum(x[1]for x in results),'expansion',sum(x[2]for x in results))

with tempfile.TemporaryDirectory()as d:
    d=Path(d)
    (d/'build.py').write_bytes((src/'build.py').read_bytes())
    extra="""    if priority==87u || priority==88u {
        let old=old_arrange(w,68u);
        let newp=route_order(w,3u);
        var head=old.order;
        var remaining=newp.order;
        if priority==87u {head=newp.order; remaining=old.order;}
        each i in w.n {
            let g=w.goal[head[i]];
            if g!=w.n && g!=head[i] {
                var pos=0u;
                while remaining[pos]!=head[i] {pos=pos+1u;}
                while pos>0u {
                    remaining[pos]=remaining[pos-1u];
                    pos=pos-1u;
                }
                remaining[0u]=head[i];
                break;
            }
        }
        return Rows(remaining,old.observations+newp.observations);
    }
"""
    (d/'path.boy').write_text((src/'path.boy').read_text().replace('    if priority>=81u',extra+'    if priority>=81u').replace('policy>86u','policy>88u').replace('12288u','13056u'))
    run([sys.executable,'-B',d/'build.py',root,d/'exe'],check=True)
    test(d/'exe')
