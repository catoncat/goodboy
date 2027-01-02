"""Post-hoc diagnostic from the single misplaced trust at query 96. No retuning."""
from audit import *
from report import tabulate

def test(d):
    d.mkdir()
    actual=collect('IJK')
    v=[r for r in traces(E/'final') if r['family'][0] in 'IJ' and r['method']=='ship' and r['step']=='96' and r['use']=='1' and r['exact']=='0']
    assert len(v)==1
    case=int(v[0]['task'])
    base=decode(v[0]['proposal'])
    variants=[('one',bytes(y^int(x==i) for x,y in enumerate(base))) for i in range(256)]
    assert len({t for _,t in variants})==256 and all(support(t)==255 for _,t in variants)
    assert sum(t==actual[case][1] for _,t in variants)==1
    run,dt,wall=launch([BUILD/'goodboy-inquire'],[('base',base)]+variants)
    tabulate(d/'cost.csv','devices cpu_ms wall_ms',[(len(run),dt,wall)])
    ordinary,snaps=run[0]
    assert snaps[2][0]==base and snaps[2][1]==1
    assert ordinary==list(zip(bytes.fromhex(v[0]['points']),decode(v[0]['readings'])))
    records=[]
    for i,(obs,h) in enumerate(run[1:]):
        truth=variants[i][1]
        at=next((j for j,(x,y) in enumerate(ordinary,1) if x==i),0)
        assert obs[:at-1 if at else 96]==ordinary[:at-1 if at else 96]
        if at: assert obs[at-1]==(i,truth[i])
        for stage,(table,adopt,note) in enumerate(h):
            n=STAGES[stage]
            hit=0<at<=n
            if not hit: assert (table,adopt,note)==snaps[stage]
            if hit: assert table[i]==truth[i]
            lower=int(fields(note)['min'])
            assert lower==bound(obs[:n])
            records.append([i,n,at if hit else 0,lower,int(table==truth),int(adopt),sum(x!=y for x,y in zip(table,truth)),fields(note)['break']])
    tabulate(d/'single.csv','exception queries found_at min exact trusted errors break',records)
    for n in STAGES:
        batch=[r for r in records if r[1]==n]
        hits=[r for r in batch if r[2]]
        assert len(hits)==n
        print('single-position changes',n,'detected',len(hits),'of',len(batch),'fully corrected',sum(r[4] for r in hits),
              'proved >4',sum(r[3]>4 for r in hits),'wrongly trusted when hit / when missed',
              sum(r[5]*(1-r[4]) for r in hits),sum(r[5]*(1-r[4]) for r in batch if not r[2]))
if __name__=='__main__':test(Path(sys.argv[1]))
