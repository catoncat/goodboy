"""Compare every repair to the original at identical locations and adoption flags."""
from audit import *
from report import tabulate
from probe_mend import candidates,scenarios

def earlier(d):
    solvers=candidates()
    for key in ['direct','adapt']:solvers[key][0][0]=BUILD/'open-mend-first'
    evaluate(d,scenarios()+collect('IJK'),solvers,False)

def later(d):
    evaluate(d,collect('LM'),candidates(),False)

def summarize(d):
    d.mkdir()
    seen=set(t for _,t in dev.cases()+scenarios()+collect('GHIJK'))
    fresh=[]
    for label,t in collect('LM'):
        fresh.append([label,int(t not in seen),support(t).bit_count()])
        seen.add(t)
    tabulate(d/'fresh.csv','family fresh support',fresh)
    out=[];shifts=[]
    for key,groups in [('mend-dev',['s','IJ','K']),('mend-guard',['s','IJ','K']),('mend-test',['L','M'])]:
        v=list(traces(E/key))
        for a in groups:
            for n in STAGES:
                w=[r for r in v if r['family'][0]in a and int(r['step'])==n]
                ref={r['task']:r for r in w if r['method']=='ship'}
                for name in ('ship','direct','adapt'):
                    h=[r for r in w if r['method']==name]
                    assert len(h)==len(ref)
                    right=better=worse=wrong=used=part=0
                    for r in h:
                        src=ref[r['task']]
                        assert all(r[i]==src[i]for i in ('points','readings','use','actual','lower','family'))
                        assert src['proposal']==r['proposal'] or r['use']=='0'
                        m=fields(r['note']).get('mend')
                        if m:
                            used+=1
                            if not m.endswith('/255'):part+=1
                        assert (m is not None) or r['proposal']==src['proposal']
                        right+=int(r['exact'])
                        wrong+=int(r['errors'])
                        delta=int(r['exact'])-int(src['exact'])
                        better+=int(delta>0)
                        worse+=int(delta<0)
                        if delta:shifts.append([key,a,n,name,r['task'],delta,src['errors'],r['errors'],m])
                    out.append([key,a,n,name,len(h),right,better,worse,wrong,used,part])
    tabulate(d/'comparison.csv','run group queries method n exact won lost errors repaired changed_projection',out)
    tabulate(d/'switches.csv','run group queries method task gain old_errors new_errors rule',shifts)
    for r in out:
        if r[2]==96:print(*r)
if __name__=='__main__':
    if sys.argv[1]=='run':later(Path(sys.argv[2]))
    elif sys.argv[1]=='summarize':summarize(Path(sys.argv[2]))
    else:raise SystemExit(2)
