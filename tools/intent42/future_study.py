"""Measure execution and verify the quotient independently of the compiler's optimizer."""
from pathlib import Path
import tempfile,json,sys,time,itertools,random
from statistics import median
from future import Contract,synth,compile_program,migration,HERE,ROOT,MASK
from discover import blocks,application,run,sha,dig
FILES=['future.py','future_study.py','../goodboy-future','front.py','compiler.py']

def streams(row):
    return bytes(45 if x=='undo' else 33 if x=='?' else x+48 for x in row)+b'\n'

def oracle(m,row,length=False):
    # Independent histogram updates, no decomposed columns. The stored
    # history here belongs to the reference checker only.
    out=[];counts=[0]*len(m);total=0;stack=[]
    def ask(): out.append(str(total)+(f' {len(stack)}' if length else ''))
    for x in row:
        if x=='?': ask();continue
        if x=='undo':
            if not stack: continue
            x=stack.pop()
            counts[x]-=1
            total=(total-sum(v*m[i][x] for i,v in enumerate(counts)))&MASK
        else:
            total=(total+sum(v*m[i][x] for i,v in enumerate(counts)))&MASK
            stack.append(x);counts[x]+=1
    ask()
    return ('\n'.join(out)+'\n').encode()

def shortest(c,m):
    # Exhaust all suffixes through the claimed witness length on small
    # histories. A failed finite search is not the equivalence proof.
    def observable(h,s):
        a=list(h)
        for x in s:
            if x=='undo': a=a[:-1]
            else: a.append(x)
        total=sum(m[i][j] for pos,j in enumerate(a) for i in a[:pos])&MASK
        return (total,len(a)) if c.length else (total,)
    hs=[list(h) for n in range(3) for h in itertools.product(range(c.d),repeat=n)]
    ops=list(range(c.d))+(['undo'] if c.undo else [])
    checked=[0,0]
    for a,b in itertools.combinations(hs,2):
        found=c.spark(a,b)
        limit=found.get('steps',3)
        first=next((k for k in range(limit+1) for s in itertools.product(ops,repeat=k)
                    if observable(a,s)!=observable(b,s)),None)
        assert first==found.get('steps')
        if first!=None:
            seq=c.encode(found['shortest'])
            assert observable(a,seq)==found['left'] and observable(b,seq)==found['right']
        checked[int(first==None)]+=1
    return checked

def bench(c,fee,seed,work):
    m=[[fee(a,b) for b in range(c.d)] for a in range(c.d)]
    assert m==[list(row) for row in c.m]
    plan=synth(c)
    result=dict(plan=plan,builds={},seed=seed)
    if c.d<=4: result['distinguish']=shortest(c,m)
    apps={}
    for key,ref in [('hist',True),('future',False)]:
        apps[key],result['builds'][key]=application(work,key,compile_program(c,plan,ref))
    rng=random.Random(seed)
    ops=list(range(c.d))+(['undo'] if c.undo else [])
    depth=5 if c.d<=4 else 2
    histories=[r for n in range(depth+1) for r in itertools.product(ops,repeat=n)]
    histories.extend([[rng.choice(ops+['?']) for _ in range(n)] for n in [7,65,159,311]])
    histories.append([c.d-1]*105013+(['undo']*11 if c.undo else []))
    known=(b''.join(map(streams,histories)),b''.join(oracle(m,r,c.length) for r in histories))
    for app in apps.values(): run(app,work,*known)
    result['verified']=len(histories)
    runs=[]
    for n in [17971,35939,51193,67109,81063]:
        row=[]
        for i in range(n):
            if i%13201==0: row.append('?')
            if c.undo and rng.randrange(5)==0: row.append('undo')
            else: row.append(rng.randrange(c.d))
        runs.append(row)
    sample=(b''.join(map(streams,runs)),b''.join(oracle(m,r,c.length) for r in runs))
    result.update(input=sha(sample[0]),answer=sha(sample[1]),events=sum(x!='?' for r in runs for x in r),
                  runs=blocks(work,apps,sample,10,seed))
    return result

def report(rec):
    for name,r in rec['cases'].items():
        p=r['plan']
        print(name,'domain',p['dimension'],'basis',len(p['kept']),'trials',len(p['trials']),
              'refinements',len(p['refinements']),'search ms',round(p['cpu_s']*1e3,2),
              'verified histories',r['verified'],'short suffix tests',r.get('distinguish','-'))
        for k,t in r['runs'].items():
            a=r['builds'][k]
            ratios=[x['cpu_us']/y['cpu_us'] for x,y in zip(r['runs']['hist'],t)]
            print(k,'build CPU us',a['build']['cpu_us'],'bytes',a['bytes'],'CPU us',round(median(x['cpu_us'] for x in t)),
                  'wall us',round(median(x['wall_ns'] for x in t)/1e3),'RSS KiB',round(median(x['rss_bytes'] for x in t)/1024),
                  'vs hist',round(median(ratios),4),'wins',sum(x>1 for x in ratios))
    if 'migration' in rec: print(rec['migration'])

def entry(mode):
    files={f:dig(HERE/f) for f in FILES}
    result=dict(files=files,cases={})
    if mode=='freeze':
        def c(name): return Contract((ROOT/'tests'/('billing'+name+'.future')).read_text())
        a=c('');b=c('-changed');pop=c('-undo')
        newcount=Contract(a.source.replace('observe total','observe total, length'))
        # Separate evaluator for this two-region tariff.
        def charge(x,y): return 49+72*((x-y)%2)+[0,30,9][y//2-x//2]
        def changed(x,y): return charge(x,y)+10*int(y//2>x//2 and (x-y)%2==0)
        entries=[('base',a,charge),('changed',b,changed),('undo',pop,charge),('length',newcount,charge)]
        result.update(migration=migration(a,b),unchanged=migration(a,a,2),
                      sparks={k:x.spark([0,3],[1,2]) for k,x,_ in entries},
                      count_example=newcount.spark([],[0]),empty=b.spark([0,2],[2,0]))
        seed=230711
    else:
        path=Path(sys.argv[3])
        record=json.loads(path.read_bytes())
        assert record['files']==files
        result.update(freeze=dig(path),sealed=dig(HERE/'future_case.py'))
        from future_case import case
        source,fee,result['note']=case()
        entries=[('sealed',Contract(source),fee),('undo',Contract(source.replace('allow append','allow append, undo')),fee)]
        seed=int(result['freeze'][:16],16)
    for name,c,fee in entries:
        with tempfile.TemporaryDirectory(prefix='gb-future-') as folder:
            result['cases'][name]=bench(c,fee,seed,Path(folder))
            print(name,'passed',flush=True)
    return result

if __name__=='__main__':
    mode=sys.argv[1];dst=Path(sys.argv[2])
    if mode=='report': report(json.loads(dst.read_bytes()))
    else:
        assert mode in ('freeze','test')
        rec=entry(mode)
        dst.write_text(json.dumps(rec,separators=(',',':'))+'\n')
        report(rec)
