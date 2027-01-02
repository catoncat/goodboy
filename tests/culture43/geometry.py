"""Select probing programs by distinguishability of observations, before seeing a task."""
from run import *
MASKS=[[i for i in range(256) if i.bit_count()==d] for d in range(1,5)]
def trace(msg):
    x=0;out=[]
    for t in range(24):out.append(x);x^=msg[t%len(msg)]
    return out
def value(m):
    steps=trace(m)
    return tuple(sum(len({s&mask for s in steps})==1<<k for mask in masks) for k,masks in enumerate(MASKS,1))+(-len(m),)
def mend(m,r):
    visits=trace(m)
    for k,masks in enumerate(MASKS,1):
        failures=[mask for mask in masks if len({s&mask for s in visits})!=1<<k]
        if failures:break
    else:return m
    mask=r.choice(failures)
    seen=[s&mask for s in visits]
    missing=r.choice([s for s in range(256) if s&mask==s and s not in seen])
    indices=[i for i in range(1,24) if seen.count(seen[i])>1]
    if not indices:return m
    t=r.choice(indices);delta=seen[t]^missing
    patch=bytearray(m)
    patch[(t-1)%len(m)]^=delta;patch[t%len(m)]^=delta
    return bytes(patch)
def evaluate(student,out):
    out.mkdir()
    archive=json.loads((E/'snapshots.json').read_text())
    proposals=[];families=[];begin=costs()
    with (out/'evolution.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow('chain method generation slot program one two three four bytes selected'.split())
        for c,family in enumerate(archive):
            start=bytes.fromhex(family['ancestor']);group={'ancestor':start,'prior':bytes.fromhex(family['inherit'])}
            for mode in ('random','plain','intervene'):
                m=start;best=None
                for i in range(16):
                    r=random.Random(630810+7919*c+i)
                    options=propose(m,r)
                    if mode=='random':options=[tape(r,r.randrange(8,17)) for _ in range(8)]
                    if mode=='intervene':options[-3:]=[mend(m,r) for _ in range(3)]
                    scores=list(map(value,options));win=max(range(8),key=scores.__getitem__)
                    for j,p in enumerate(options):w.writerow((c,mode,i+1,j,p.hex(),*scores[j][:4],len(p),int(win==j)))
                    m=options[win]
                    if best is None or scores[win]>best[0]:best=scores[win],m
                group[mode]=best[1]
            families.append(group)
    (out/'cost.log').write_text(f'proposals {6*3*16*8} cpu_s {costs()-begin:.4f}\n')
    # Independently reconstruct the exclusion list; the discovery code never sees these tables.
    excluded=set()
    for c in range(2):
        for i in range(8):cases(59334+18031*c+i,['table']*12,12,excluded)
    kinds=['table']*48+['pair']*24+['mux']*24+['weight']*24+['dense']*24
    cases(573074,kinds,144,excluded)
    for c in range(6):
        for i in range(16):cases(630810+18031*c+i,['table']*12,12,excluded)
    old=cases(845351,kinds,144,excluded)
    assert b''.join(k.encode()+b' '+v+b'\n' for k,v in old)==(E/'held.txt').read_bytes()
    tasks=cases(7965221,kinds,144,excluded)
    (out/'held.txt').write_bytes(b''.join(k.encode()+b' '+v+b'\n' for k,v in tasks))
    with (out/'scores.csv').open('w') as f,(out/'detail.csv').open('w') as h:
        w=csv.writer(f,lineterminator='\n');w.writerow('chain arm program one two three four bytes pass wrong none'.split())
        detail=csv.writer(h,lineterminator='\n');detail.writerow('chain arm task kind status rule'.split())
        for c,group in enumerate(families):
            res=stage(student,list(group.values()),tasks)
            for (arm,m),(good,bad,_,answers) in zip(group.items(),res):
                w.writerow([c,arm,m.hex(),*value(m)[:4],len(m),good,bad,len(tasks)-good-bad])
                detail.writerows([c,arm,i,*ans] for i,ans in enumerate(answers))
if __name__=='__main__':evaluate(Path(sys.argv[2]).resolve(),Path(sys.argv[1]).resolve())
