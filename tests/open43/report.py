"""Derive all split scores and a positive and negative replay from the locked traces."""
from audit import *
def tabulate(path,header,rows):
    with path.open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)

def report(d):
    d.mkdir()
    rows=list(traces(E/'final'))
    result=[];pairs=[];groups=[]
    for authors in ('IJ','K'):
        part=[r for r in rows if r['family'][0] in authors]
        for n in STAGES:
            last=[r for r in part if int(r['step'])==n]
            sol={r['task'] for r in last if r['method']=='ship' and r['exact']=='1'}
            for name in dict.fromkeys(r['method'] for r in last):
                v=[r for r in last if r['method']==name]
                assert len(v)==96*len(authors)
                ok={r['task'] for r in v if r['exact']=='1'}
                dif=[r for r in v if int(r['refute_at'])]
                total=len(v)*(256-n)
                right=total-sum(int(r['errors']) for r in v)
                good=sum(int(r['use']) for r in v if r['task'] in ok)
                bad=sum(int(r['use']) for r in v if r['task'] not in ok)
                result.append((authors,n,name,len(v),len(ok),right,total,round(100*right/total,3),good,bad,good-4*bad,len(dif),sum(int(r['exact']) for r in dif)))
                pairs.append((authors,n,name,len(sol-ok),len(ok-sol),len(sol&ok),len(v)-len(sol|ok)))
                if name=='ship':
                    for dim,attr in [('family',lambda r:r['family']),('switches',lambda r:int(r['actual']).bit_count())]:
                        for group in sorted({attr(r) for r in v}):
                            h=[r for r in v if attr(r)==group]
                            groups.append((authors,n,dim,group,len(h),sum(int(r['exact']) for r in h),
                                sum(int(r['use']) for r in h if r['exact']=='1'),sum(int(r['use']) for r in h if r['exact']=='0'),
                                sum(int(r['lower']).bit_count()>4 for r in h),
                                sum(int(r['actual']).bit_count()==int(r['lower']).bit_count() for r in h)))
    tabulate(d/'split.csv','authors queries method n exact hidden_ok hidden_total hidden_pct adopted_ok adopted_bad utility refuted fixed',result)
    tabulate(d/'deltas.csv','authors queries other ship_only other_only both neither',pairs)
    tabulate(d/'detail.csv','authors queries dimension value n exact adopted_ok adopted_bad proven_gt4 tight',groups)
    # Illustrations chosen after scoring. Neither index enters the solver or the metrics.
    truth=collect('IJK')
    for name,task in [('example',144),('miss',70)]:
        seq=[r for r in rows if r['method']=='ship' and int(r['task'])==task]
        family,table=truth[task]
        full=full_case(family,table)
        obs,checks=full
        assert seq[-1]['readings']==''.join(str(y)for x,y in obs[:96])
        rec=dict(task=task,family=family,history=seq,wrong=[x for x,y in enumerate(table) if int(seq[-1]['proposal'][x])!=y],
                 verified=checks[-1][2])
        (d/(name+'.json')).write_text(json.dumps(rec,indent=1)+'\n')
        verified=name=='miss'
        cmd=[BUILD/'goodboy-inquire']+(['verify'] if verified else [])
        replies='?\n'+''.join(str(y)+'\n'for x,y in obs[:256 if verified else 96])
        prefix='miss-' if verified else ''
        (d/(prefix+'replies.txt')).write_text(replies)
        (d/(prefix+'transcript.txt')).write_bytes(sp.check_output(cmd,input=replies.encode()))
def full_case(family,t):
    return full([(family,t)])[0][0]
if __name__=='__main__':report(Path(sys.argv[1]))
