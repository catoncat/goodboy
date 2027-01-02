"""Compare *frozen* v93 memories on fresh domains, charging any retry."""
import csv, tempfile, argparse
from pathlib import Path
from collections import Counter
from evaluate import groups, report, F, METRICS
from effort import fixed

FINAL = ('final1','final2','final3','final4')
EXTRA = ('seeds','forward_states','forward_visits','forward_steps','reverse_states','reverse_visits')
CANDIDATES = [*range(20),*range(21,26)]
def metrics(cost):
    v,e,s,_,_,r,h,b = cost[:8]
    return v+e+s+r+h+b, v, e, s

def summary(rows,labels):
    print('inputs',len(rows),'answers',dict(sorted(Counter(r[3] for r in rows).items())))
    def total(k): return sum(metrics(row[-1][k])[0] for row in rows)
    best=min(CANDIDATES,key=total)
    items=[('original',20),('cache',0),('fixed16',16),('graph21',21),('posthoc'+str(best),best)]
    print('name work_estimate visits expansions rule_calls retries unknown wins/ties/losses_by_estimate_vs_fixed15')
    for name,key in items+[(v,None) for v in labels]:
        picks=[row[2][labels.index(name)] if key is None else key for row in rows]
        sums=[0]*4
        retries=unknown=0
        diffs=[]
        for row,k in zip(rows,picks):
            assert not any(row[4])
            spent=metrics(row[-1][k])
            sums=[x+y for x,y in zip(sums,spent)]
            diffs.append(spent[0]-metrics(row[-1][15])[0])
            retries+=int(k!=20 and k in row[5])
            unknown+=int(k in row[5] and 20 in row[5])
        print(name,*sums,retries,unknown,sum(x<0 for x in diffs),diffs.count(0),sum(x>0 for x in diffs))
        if name=='after553':print('chosen',dict(sorted(Counter(picks).items())),flush=True)

def evaluate(dest,course):
    dest.mkdir(exist_ok=True,parents=True)
    recipes={'fixed15':(course/'fixed.mem').read_text().strip(),'shuffled':(course/'shuffled.mem').read_text().strip()}
    for r in csv.DictReader((course/'growth.tsv').open(),delimiter='\t'):
        recipes['after'+r['count']]=r['memory']
    assert recipes['fixed15']==fixed(15)
    assert recipes['after553']==(course/'course.mem').read_text().strip()
    rows=[]
    with tempfile.TemporaryDirectory(prefix='gb-charge-') as tmp, (dest/'trials.tsv').open('x') as out:
        w=csv.writer(out,delimiter='\t',lineterminator='\n')
        w.writerow(('family','index',*recipes,'optimum','method','exhausted',*METRICS,*EXTRA))
        for name,model,cases in groups('final',FINAL):
            subset=list(report(Path(tmp),name,model,cases,list(recipes.values()),93))
            for nm,i,choices,opt,fees,unknown,trials in subset:
                for k,t in enumerate(trials):
                    w.writerow((nm,i,*choices,opt,k,int(k in unknown),*t))
            rows.extend(subset)
            print(name)
            summary(subset,list(recipes))
    print('all')
    summary(rows,list(recipes))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dest',type=Path,help='new trials.tsv goes here')
    p.add_argument('--course',type=Path,default=F/'final')
    a=p.parse_args()
    evaluate(a.dest,a.course)
