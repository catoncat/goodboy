"""Paired evaluation. Run with --live OUTPUT exactly once to collect a new model batch."""
from pathlib import Path
import argparse,csv,hashlib,json,subprocess,sys,math,tempfile
here=Path(__file__).resolve().parent
root=here.parents[1]
tools=root/'tools/quay43'
sys.path.insert(0,str(tools))
from replay import simulate
E=root/'evidence/quay43'
G=root/'build/goodboy'
def sub(argv,data):
    return subprocess.check_output(argv,input=data,text=True,timeout=60).splitlines()
def compile_at(app,*src):
    subprocess.run([G,'release',app,*src],check=True)
def report(app,outputs):
    lessons=(here/'course.tsv').read_text().splitlines()
    rows=[s.split('\t') for s in (here/'unseen.tsv').read_text().splitlines()]
    assert len(set(t[0] for t in rows))==len(rows)
    with tempfile.TemporaryDirectory() as tmp:
        dst=Path(tmp)/'route'
        for label,src,n in [('empty','examples/route.boy',0),('first','tests/quay43/first.boy',24),
                          ('four','examples/route.boy',4),('twelve','examples/route.boy',12),('local','examples/route.boy',24)]:
            compile_at(dst,root/src,here/'predict.boy')
            lesson=[v for l in lessons[:n] for v in l.split('\t')[2:]]
            result=sub([dst],'\n'.join([str(n),*lesson,*[t[3] for t in rows]])+'\n')
            assert len(result)==len(rows) and set(result)<=set('01234')
            ok=sum(r==t[2] for r,t in zip(result,rows))
            unsure=result.count('4')
            print(f'{label}: correct={ok} wrong={len(rows)-ok-unsure} abstain={unsure}')
            outputs[label]=result
    # A synthetic private release, no alternative. Its mirror keeps the promise.
    inputs=[f'{i} request 2 {z} 0 0 2 1 - 0 {note}' for i,_,z,note in rows]
    raw=sub([app],'\n'.join([str(len(lessons)),*lessons,*inputs])+'\n')
    asks=[x for x in raw if x.startswith('ask\t')]
    assert asks==['ask\t'+r[0]+'\t'+r[3] for r,a in zip(rows,outputs['local']) if a=='4']
    return rows,lessons,asks
def evaluate(app,rows,lessons,receipt,outputs,path):
    a=receipt['replies']
    lag=min(60,math.ceil(receipt['elapsed_ms']/60000))
    print(f"advisor: {len(a)} notes / {receipt['calls']} batch / {receipt['elapsed_ms']} ms / {lag} simulated minutes")
    monitor={}; paired=[]
    for claim in [1,2]:
        for mode in ['local','monitor','assist']:
            starts=[f'{i} {mode} {claim} {z} 0 0 2 1 {i}:{a.get(i,4)} {lag} {note}' for i,_,z,note in rows]
            runs=simulate(app,starts,lessons)
            missed=[r[1][0] for r in runs]
            sales=sum(1-m for m in missed)
            assert not any(r[1][1] for r in runs)
            assert sum(r[1][5] for r in runs)==(0 if mode=='local' else len(a))
            print(f'claim={claim} {mode}: breakfasts={sales}/{len(rows)} broken=0 calls_to_places={sum(r[1][4] for r in runs)}')
            if claim==1: assert not sales
            if mode=='monitor':monitor[claim]=missed
            if mode=='assist':
                pairs=list(zip(monitor[claim],missed))
                print('  vs monitor saved',pairs.count((1,0)),'lost',pairs.count((0,1)))
            if claim==2:outputs[mode+'Sold']=[str(1-m) for m in missed]
    outputs['suggested']=[str(a.get(x[0],'-')) for x in rows]
    blended=[str(a.get(t[0],r)) for t,r in zip(rows,outputs['local'])]
    print('combined route correct',sum(r==t[2] for r,t in zip(blended,rows)),'of',len(rows))
    with path.open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(['id','group','truth',*outputs])
        for j,t in enumerate(rows):w.writerow([*t[:3],*[outputs[z][j] for z in outputs]])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('app',type=Path)
    p.add_argument('--live',metavar='NEW_AUDIT',type=Path)
    p.add_argument('--save',metavar='NEW_TABLE',type=Path)
    opt=p.parse_args()
    if not __debug__:raise SystemExit('please enable assertions')
    app=opt.app.resolve()
    results={}
    rows,lessons,asks=report(app,results)
    if opt.live:
        sub([sys.executable,'-B',tools/'advise.py','--live','--timeout','50','--audit',opt.live],'\n'.join(asks)+'\n')
    receipt=json.loads((opt.live or E/'batch.json').read_text())
    assert set(receipt['replies'])=={r.split('\t')[1] for r in asks}
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'paired.tsv'
        evaluate(app,rows,lessons,receipt,results,path)
        if opt.save:
            with opt.save.open('xb') as f:f.write(path.read_bytes())
        else:assert path.read_bytes()==(E/'paired.tsv').read_bytes()
