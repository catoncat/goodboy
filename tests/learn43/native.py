"""Replay the course and evaluate native commands without exposing exam labels."""
from measure import *
from statistics import median
GB=R/'build/goodboy'
def call(*args,stdin='',record=None,repeat=1):
    costs=[];out=None
    for _ in range(repeat):
        before=cpu()
        proc=sp.run([GB,*args],input=stdin,text=True,stdout=sp.PIPE,stderr=sp.PIPE,env=ENV)
        costs.append(round((cpu()-before)*1000,3))
        if proc.returncode:raise ValueError((args,proc.stderr[-600:]))
        stable=[tuple(row.split()[:2]) for row in proc.stdout.splitlines()]
        if out is not None:assert stable==out
        out=stable
        if record:record.write_text(proc.stderr)
    return proc.stdout,median(costs)
def course(d,out,lib):
    cases=original(lib,d/'arena')
    for mode in ['rank','merge']:
        db='-';prev=0
        for n in (10,50,100):
            data=''.join(q+''.join(f'{i//57-28} {i%57-28} {v}\n' for i,v in enumerate(g)) for _,_,q,g in cases[prev:n])
            dest=out/f'{mode}-{n}.db'
            text,ms=call('study',mode,db,dest,'3261',stdin=data,record=out/f'{mode}-{n}.log')
            lines=text.splitlines()
            assert len(lines)==n-prev
            for ii,(line,(_,i,q,g)) in enumerate(zip(lines,cases[prev:n])):
                term,tries,us,pass1=line.split()
                assert (check(lib,term,g)[0]=='pass')==bool(int(pass1))
                with (out/'train.csv').open('a') as f:print(mode,i,term,tries,us,pass1,sep=',',file=f)
            print(mode,n,ms,len(dest.read_bytes()),sep=',',file=(out/'training-cost.csv').open('a'))
            if mode=='rank':assert dest.read_bytes()==(d/'revised-f'/f'{n}.db').read_bytes()
            prev=n;db=dest
    for kind in ['active','random']:
        t,ms=call('reflect',out/'rank-100.db',out/(kind+'.db'),kind,record=out/(kind+'.log'))
        (out/(kind+'.csv')).write_text(t)
        print(kind,100,ms,(out/(kind+'.db')).stat().st_size,sep=',',file=(out/'training-cost.csv').open('a'))
def change(rows,points):
    alt=[]
    for group,i,raw,g in rows:
        q=[tuple(map(int,s.split()[:2])) for s in raw.splitlines()]
        for k,p in enumerate(points):
            if p not in q:q[7-k]=p
        assert len(set(q))==12
        obs=''.join(f'{x} {y} {g[(x+28)*57+y+28]}\n' for x,y in q)
        alt.append((group,i,obs,g))
    return alt
def evaluate_native(lib,out,mode,db,rows,repeats):
    text,ms=call('infer',db,stdin=''.join(r[2] for r in rows),repeat=repeats)
    records=[]
    for r,entry in zip(rows,text.splitlines()):
        g,i,obs,truth=r
        expr,tr,us,ok=entry.split()
        verdict,bad=check(lib,expr,truth)
        assert int(tr)<=16000 and verdict!='invalid'
        inner=''
        if verdict=='wrong':
            pred=grid(lib,expr)
            inner=int(all(truth[x*57+y]==pred[x*57+y] for x in range(16,41) for y in range(16,41)))
        records.append((mode,g,i,verdict,expr,int(tr),int(us),bad,inner))
    assert len(records)==len(rows)
    with (out/'detail.csv').open('a') as f:csv.writer(f,lineterminator='\n').writerows(records)
    return records,ms
def run_suite(d,out,version,repeats=3):
    out.mkdir()
    lib=oracle(d)
    rows=exam(lib,d/f'bank{version}.csv')
    if not (out.parent/'memory').exists():
        state=out.parent/'memory';state.mkdir()
        (state/'training-cost.csv').write_text('mode,to,process_ms,bytes\n')
        (state/'train.csv').write_text('mode,id,term,tries,us,passed\n')
        course(d,state,lib)
    state=out.parent/'memory'
    (out/'detail.csv').write_text('snapshot,group,id,status,expression,tries,cpu_us,counterexample,inner_identical\n')
    (out/'scores.csv').write_text('mode,pass,wrong,none,tries,query_us,process_ms,gained,lost,first,first_tries\n')
    answers={}
    points=[tuple(map(int,l.split())) for l in call('questions',state/'merge-100.db')[0].splitlines()]
    (out/'queries.txt').write_text(str(points)+'\n')
    def inspect(label,db,inputs,baseline='empty'):
        r,ms=evaluate_native(lib,out,label,db,inputs,repeats)
        answers[label]=r
        base=answers[baseline]
        gain=sum(x[3]=='pass' and y[3]!='pass' for x,y in zip(r,base))
        loss=sum(x[3]!='pass' and y[3]=='pass' for x,y in zip(r,base))
        if label.startswith('merge-') and inputs is rows:
            assert all(x[4]==y[4] and x[5]<=y[5] for x,y in zip(r,base) if y[4]!='?')
        if label in ('active','random'):
            assert all(x[4]==y[4] and x[5]<=y[5] for x,y in zip(r,base) if y[4]!='?')
        vals=[label,*summary(r),ms,gain,loss,r[0][3],r[0][5]]
        with (out/'scores.csv').open('a') as f:print(*vals,sep=',',file=f)
        print(version,*vals,flush=True)
    inspect('empty','-',rows)
    for key in ('rank','merge'):
        for k in (10,50,100):inspect(f'{key}-{k}',state/f'{key}-{k}.db',rows)
    for key in ('active','random'):inspect(key,state/f'{key}.db',rows,'rank-100')
    for key,pts in [('fixed',[(0,0),(28,-27)]),('learnt',points)]:
        inp=change(rows,pts)
        for db in ['empty','rank-100','merge-100']:
            inspect(f'{key}/{db}',state/f'{db}.db' if db!='empty' else '-',inp,db)
    if version==2:
        for key in (0,10,50,100):
            prior=[(r['expression'],int(r['tries']))for r in csv.DictReader((d/'blind-f/detail.csv').open()) if r['snapshot']==str(key)]
            assert [(r[4],r[5]) for r in answers[f'rank-{key}' if key else 'empty']]==prior
if __name__=='__main__':
    d=Path(sys.argv[1]).resolve()
    for v in map(int,sys.argv[3:]):run_suite(d,d/sys.argv[2]/str(v),v)
