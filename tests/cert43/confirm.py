"""Cross-check the standalone example and measure a different observable."""
from rollout import *
def confirm(d,exe,product):
    ts=[bytes(int(x>>j&1)^int((x&m)==z) for x in range(256)) for m,j,z,_ in instruments()]
    assert len(set(ts))==4480 and not set(ts)&(prior()|{t for _,t in truthset()}|{t for *_,t in instruments()})
    measure(d,exe,{'binary':ts},'78')
    expected={}
    for file in (D/'refine/traces.csv.gz',d/'traces.csv.gz'):
        for r in csv.DictReader(gzip.open(file,'rt')):
            if r['method']=='8':expected[r['family'],int(r['index'])]=r['status'],r['probes']
    with (d/'verified.csv').open('w') as out,(d/'product-time.csv').open('w') as perf:
        w=csv.writer(out,lineterminator='\n');w.writerow('family cases unique queries'.split())
        b=csv.writer(perf,lineterminator='\n');b.writerow('family cpu_ms wall_ms'.split())
        for k,group in [('original',[t for _,t in truthset()]),('stress',[bytes(int(x&m==m) for x in range(256)) for m in range(1,256) if m.bit_count()<=4]),('visible',[t for *_,t in instruments()]),('binary',ts)]:
            raw,cpu,wall=runearly(product,group,'?')
            b.writerow((k,cpu,wall))
            good=0
            for i,(t,(obs,r)) in enumerate(zip(group,raw)):
                status=validate(obs,t,r)
                assert (status,bytes(x for x,y in obs).hex())==expected.pop((k,i))
                good+=status=='unique'
            w.writerow([k,len(group),good,sum(len(obs) for obs,r in raw)])
            print('verified',k,len(group),good,flush=True)
    assert not expected
if __name__=='__main__':confirm(Path(sys.argv[1]),*map(lambda x:Path(x).resolve(),sys.argv[2:4]))
