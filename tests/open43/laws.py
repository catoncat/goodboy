"""Post-run falsification of the actual clauses the standalone learner printed.
Report every printed rule, including ones later refuted, without feeding back labels.
"""
from report import tabulate
from audit import *
def laws(d):
    d.mkdir()
    ts=collect('IJK')
    claims=[];examples=[]
    for r in traces(E/'final'):
        if r['method']!='ship':continue
        task,n=int(r['task']),int(r['step'])
        t=ts[task][1]
        obs=set(bytes.fromhex(r['points']))
        pred=decode(r['proposal'])
        note=fields(r['note'])
        kind=next(k for k in ('project','edit','xor') if k in note)
        if kind=='project':continue
        for clause in note[kind].strip(',').split(','):
            if not clause:continue
            if kind=='edit':
                p,q=map(int,clause.split('~'))
                m=p^q;delta=0
                pairs=[(x,x^m) for x in range(256) if x&m==p]
            else:
                m,delta=map(int,clause.split('/'))
                pairs=[(x,x^m) for x in range(256) if x<(x^m)]
            measured=[(x,y)for x,y in pairs if x in obs and y in obs]
            assert all(t[x]^t[y]==delta for x,y in measured)
            # 'forecast' can fill still-unseen classes using a separate vote. A
            # partially filled proposal need not obey the speculative rule there.
            if note['holes']=='0':assert all(pred[x]^pred[y]==delta for x,y in pairs)
            violations=sum(t[x]^t[y]!=delta for x,y in pairs)
            fullviol=sum(t[x]^t[x^m]!=delta for x in range(256))//2
            assert len(pairs)>len(measured)
            claims.append([r['family'][0],task,n,kind,clause,len(pairs),len(measured),violations,fullviol])
            if (task,n,clause) in [(113,96,'0~34'),(144,48,'26/2')]:
                examples.append(dict(task=task,n=n,rule=clause,paired=len(measured),total=len(pairs),
                    failures=violations,unrestricted_failures=fullviol,demonstrations=measured))
                if task==144:
                    assert 90 in obs and 64 not in obs and (90^m)==64
                    assert pred[64]==t[90]^delta==1 and t[64]==2
                else:
                    assert len(measured)==12 and len(pairs)==64 and not violations and fullviol==63
    assert len(examples)==2
    tabulate(d/'clauses.csv','author task step kind clause total observed_both failures unrestricted_failures',claims)
    (d/'two.json').write_text(json.dumps(examples,indent=1)+'\n')
    for authors in ('IJ','K'):
        for step in STAGES:
            part=[a for a in claims if a[0]in authors and a[2]==step]
            for kind in ['edit','xor']:
                h=[a for a in part if a[3]==kind]
                print(authors,step,kind,len(h),'exact',sum(a[-2]==0 for a in h),'conditional only',sum(a[-2]==0<a[-1] for a in h))
if __name__=='__main__':laws(Path(sys.argv[1]))
