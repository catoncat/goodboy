"""Reference judge. Every <=4-switch function has a completion on some four-switch table."""
from pathlib import Path
import csv, json
E=Path(__file__).resolve().parents[2]/'evidence'
MASKS=[m for m in range(256) if m.bit_count()==4]
def witness(readings):
    # Either return the unique total function, two distinct witnesses, or no model.
    first=None
    for m in MASKS:
        t={}
        for x,y in readings:
            v=x&m
            if t.setdefault(v,y)!=y:break
        else:
            if len(t)<16:
                a=bytes(t.get(x&m,0) for x in range(256))
                b=bytes(t.get(x&m,1) for x in range(256))
                return a,b
            value=bytes(t[x&m] for x in range(256))
            if first is not None and first!=value:return first,value
            first=value
    return first,None
def needs(f):
    return [i for i in range(8) if any(v!=f[x^(1<<i)] for x,v in enumerate(f))]
def check(t,observed):
    a,b=witness(observed)
    if b is not None:
        assert a!=b and all(a[x]==b[x]==y for x,y in observed)
        return 'ambiguous'
    if a is None:return 'outside'
    if a!=t:return 'violated'
    return 'unique'
def archive(which='behavior-run'):
    return [(k.decode(),bytes(x-48 for x in f)) for k,f in
            [row.split() for row in (E/'culture43'/which/'held.txt').read_bytes().splitlines()]]
def baseline(d):
    d.mkdir()
    with (d/'audit.csv').open('w') as out:
        w=csv.writer(out,lineterminator='\n');w.writerow('chain mode task kind prior evidence'.split())
        for which in ('behavior-run','geometry'):
            ts=archive(which);settings={}
            if which=='behavior-run':
                for row in (E/'culture43'/which/'transmission.jsonl').read_text().splitlines():
                    c,mode,i,_,_,trace,_=json.loads(row)
                    if i==16:settings[c,mode]=[trace[0][0]]+[x^u for x,_,u,_ in trace]
                rows=csv.DictReader((E/'culture43'/which/'outcomes.csv').open())
            else:
                for r in csv.DictReader((E/'culture43'/which/'scores.csv').open()):
                    steps=bytes.fromhex(r['program']);x=0;xs=[]
                    for i in range(24):xs.append(x);x^=steps[i%len(steps)]
                    settings[int(r['chain']),r['arm']]=xs
                rows=csv.DictReader((E/'culture43'/which/'detail.csv').open())
            for r in rows:
                if r.get('generation','16')!='16':continue
                key=int(r['chain']),r.get('mode',r.get('arm'))
                i=int(r['task']);k,t=ts[i]
                obs=[(x,t[x]) for x in settings[key]]
                cert=check(t,obs)
                if k!='dense':
                    assert cert in ('unique','ambiguous')
                    if cert=='unique':assert r['status']=='pass'
                if not (d/'twins.json').exists() and k!='dense' and r['status']=='pass' and cert=='ambiguous':
                    a,b=witness(obs);other=b if a==t else a
                    x=next(x for x,y in enumerate(other) if y!=t[x])
                    assert max(len(needs(t)),len(needs(other)))<=4
                    (d/'twins.json').write_text(json.dumps(dict(chain=key[0],mode=key[1],task=i,measurements=obs,
                        truth=t.hex(),rival=other.hex(),separate=[x,t[x],other[x]],support=[needs(t),needs(other)]),indent=1)+'\n')
                w.writerow([*key,i,k,r['status'],cert])
    rows=list(csv.DictReader((d/'audit.csv').open()))
    for mode in dict.fromkeys(r['mode'] for r in rows):
        rs=[r for r in rows if r['mode']==mode and r['kind']!='dense']
        print(mode,'answers',sum(r['prior']=='pass' for r in rs),'proved',sum(r['evidence']=='unique' for r in rs),
              'wrong',sum(r['prior']=='wrong' for r in rs),'of',len(rs),flush=True)
if __name__=='__main__':
    import sys
    baseline(Path(sys.argv[1]))
