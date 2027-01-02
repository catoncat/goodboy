"""A second judge. Inspect prior snapshots only after the measured run has ended."""
from judge import *
import dev
def fields(s):return dict(v.split('=',1) for v in s.split() if '=' in v)
def decode(s):return bytes(map(int,s))
def traces(path):
    with gzip.open(path/'trace.csv.gz','rt') as f: yield from csv.DictReader(f)
def bound(obs):
    # A support set must hit the difference mask of every pair with different readings.
    constraints={u^v for i,(u,a) in enumerate(obs) for v,b in obs[:i] if a!=b}
    low=next(m for m in BY_SIZE if all(m&d for d in constraints))
    return low.bit_count()
def gap(obs):
    return next(m.bit_count() for m in BY_SIZE if len({m&x for x,_ in obs})<1<<m.bit_count())
def first(proposal,obs,begin=0):
    if proposal is not None:
        for i,(x,y) in enumerate(obs[begin:],begin+1):
            if proposal[x]!=y:return f'{i}/{x}/{proposal[x]}/{y}'
    return '-'
def snapshot(r,t,old):
    a=decode(r['proposal']);n=int(r['step'])
    obs=list(zip(bytes.fromhex(r['points']),decode(r['readings'])))
    assert len(a)==256 and len(set(dict(obs)))==len(obs)==n
    assert all(a[x]==y==t[x] for x,y in obs)
    assert (a==t)==bool(int(r['exact']))
    assert sum(u!=v for u,v in zip(a,t))==int(r['errors'])
    v=fields(r['note'])
    assert int(v['min'])==bound(obs)==int(r['lower']).bit_count()<=support(t).bit_count()
    m,q=map(int,v['hide'].split('/'))
    assert q&m==q and all(x&m!=q for x,y in obs)
    assert m.bit_count()==int(v['gap'])==gap(obs)
    twin=bytes(y^int(x&m==q)for x,y in enumerate(a))
    assert all(a[x]==twin[x] for x,y in obs) and a!=twin
    assert support(bytes(x!=y for x,y in zip(twin,a)))==m
    expected=first(old,obs,n//2 if n>24 else 0)
    assert v['break']==expected
    if expected!='-':assert int(expected.split('/')[0])==int(r['refute_at'])
    else:assert r['refute_at']=='0'
    return a
def verify_all(p,t,start):
    obs,reports=[],[]
    p.stdin.write('?\n');p.stdin.flush()
    for k in (*STAGES,256):
        while len(obs)<k:ask(p,t,take(p),obs)
        tag,adopt,table,note=take(p).split(' ',3)
        assert tag=='='
        a=decode(table)
        if k==256:
            assert a==t and adopt=='verified' and int(fields(note)['min'])==support(t).bit_count()
            assert fields(note)['break']==first(reports[-1][0],obs,96)
        reports.append((a,adopt,note))
    assert take(p)=='.'
    return obs,reports
def full(ts):
    return launch([BUILD/'goodboy-inquire','verify'],ts,reader=verify_all)
def paircheck(d):
    # Start with an ordinary sensor. Use only the learner's own gap witness
    # for the alternative. No description of the discrepancy enters the solver.
    a=bytes(x&1 for x in range(256))
    orig=launch([BUILD/'goodboy-inquire'],[('root',a)])[0][0]
    mask,pattern=map(int,fields(orig[1][-1][2])['hide'].split('/'))
    b=bytes(v^int((x&mask)==pattern) for x,v in enumerate(a))
    data,_,_=full([('root',a),('changed',b)])
    assert orig[0]==data[0][0][:96]==data[1][0][:96]
    assert data[0][1][:3]==data[1][1][:3]
    assert data[0][1][2][0]==a and data[0][1][2][1]=='1'
    assert data[0][0][96][0]==data[1][0][96][0]==pattern
    assert data[0][0][96][1]!=data[1][0][96][1]
    assert fields(data[1][1][-1][-1])['break'].startswith('97/')
    assert bound(data[1][0][:96])==1 and bound(data[1][0][:97])==6
    result=dict(mask=mask,pattern=pattern,changes=[x for x in range(256) if a[x]!=b[x]],
        min_after_97=[bound(obs[:97]) for obs,r in data],
        snapshots=[note for _,_,note in data[0][1][:3]],first96=orig[0],
        nextReadings=[obs[96] for obs,_ in data],checked=[r[-1][2] for _,r in data],
        truth=[''.join(map(str,t)) for t in (a,b)])
    (d/'twins.json').write_text(json.dumps(result,indent=1)+'\n')
    print('Indistinguishable for 96 queries, predicted difference located on query 97',result['changes'])
def audit(d):
    d.mkdir()
    paircheck(d)
    allrows=[];seen={t for _,t in dev.cases()}
    with (d/'checks.csv').open('w') as f,(d/'verify-cost.csv').open('w') as g:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('author task fresh steps min gap exact trusted refuted'.split())
        c=csv.writer(g,lineterminator='\n');c.writerow('authors cases cpu_ms wall_ms'.split())
        for authors,folder in [('GH','clean'),('IJK','final')]:
            ts=collect(authors)
            data,dt,wall=full(ts)
            c.writerow((authors,len(ts),dt,wall))
            original=[r for r in traces(E/folder) if r['method']=='ship']
            assert len(original)==3*len(ts)
            # Reverse the task order with fresh process state; no carry over.
            replay=launch([BUILD/'goodboy-inquire'],ts[::-1])[0][::-1]
            for i,(k,t) in enumerate(ts):
                obs,outputs=data[i];old=None
                assert replay[i][0]==obs[:96]
                for j,n in enumerate(STAGES):
                    r=original[3*i+j];assert int(r['task'])==i and k==r['family'] and int(r['step'])==n
                    assert r['points']==bytes(x for x,y in obs[:n]).hex()
                    a=snapshot(r,t,old)
                    assert outputs[j]==(a,r['use'],r['note'])
                    assert replay[i][1][j]==(a,int(r['use']),r['note'])
                    w.writerow([k[0],i,int(t not in seen),n,fields(r['note'])['min'],fields(r['note'])['gap'],r['exact'],r['use'],int(r['refute_at']!='0')])
                    old=a
                seen.add(t)
            print('Verified every forecast, bound, counterexample, reverse order and full 256 readings',authors,len(ts),flush=True)
    for fname,method in [('clean','ship'),('final','ship')]:
        v=list(traces(E/fname))
        a=[r for r in v if r['method']==method]
        b=[r for r in (traces(E/'control') if fname=='clean' else v) if r['method']=='rush']
        assert len(a)==len(b)
        for x,y in zip(a,b):
            assert all(x[k]==y[k] for k in x if k not in ('method','note'))
    print('Standalone program identical to the chosen research variant')
if __name__=='__main__':audit(Path(sys.argv[1]))
