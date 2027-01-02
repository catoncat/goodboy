"""Read-only cross-checks based on archived proposals and traces."""
import sys,csv,gzip,json,runpy
from collections import Counter,defaultdict
from pathlib import Path
from rule import witness,needs
E=Path(__file__).resolve().parents[2]/'evidence'
D=E/'cert43'
def main():
    derived=set()
    for r in csv.DictReader((D/'AA/trials.tsv').open(),delimiter='\t'):
        m=int(r['mask'])
        table=dict(zip((x for x in range(256) if x&m==x),map(int,r['labels_ascending_submasks'])))
        derived.add(bytes(table[x&m] for x in range(256)))
    sys.path.insert(0,str(D/'AB'))
    from dev import cases
    for n,seed in ((60,1001),(80,1001),(90,2002),(180,731999)):
        derived.update(bytes(t) for _,t in cases(n,seed))
    tasks=runpy.run_path(str(D/'AC/author.py'))['tasks']()
    assert not {t for k,t in tasks}&derived
    print('Distinct recoverable AA and AB development functions',len(derived),'matches with AC',0)
    t=[(c,[x[2] for x in seq]) for c,m,i,_,_,seq,h in map(json.loads,(E/'culture43/behavior-run/transmission.jsonl').open()) if m=='partial']
    print('Exact switch gestures shared across a full chain',[len(set.intersection(*(set(z) for k,z in t if k==c))) for c in range(6)])
    for fn in ('refine','confirmation'):
        data=defaultdict(dict)
        for a in csv.DictReader(gzip.open(D/fn/'traces.csv.gz','rt')):
            data[a['family'],int(a['index'])][a['method']]=a
        for name in sorted(set(k[0] for k in data)):
            pairs=Counter((v['7']['status']=='unique',v['8']['status']=='unique') for k,v in data.items() if k[0]==name)
            print(name,'kept gained lost neither',*[pairs[x] for x in [(1,1),(0,1),(1,0),(0,0)]])
    for r in (D/'preaudit/twins.json',D/'final/example.json'):
        rec=json.loads(r.read_text());a,b=(bytes.fromhex(rec[k]) for k in ('truth','rival'))
        obs=rec.get('measurements') or rec['observations'][:-1]
        assert a!=b and max(len(needs(a)),len(needs(b)))<=4 and all(a[x]==b[x]==y for x,y in obs)
        x,y,z=rec.get('separate') or rec['last']
        assert y!=z and (a[x],b[x])==(y,z)
        if 'last' in rec:assert witness(rec['observations'])==(a,None)
        print(r.name,'common readings',len(obs),'difference',x,y,z)
    cuts=list(csv.DictReader((D/'rare/cutoffs.csv').open()))
    print('Folded design on AC',sum(r['method']=='folded' and r['earliest']!='-' for r in cuts))
if __name__=='__main__':main()
