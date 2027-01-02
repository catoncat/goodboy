"""Second fresh exam. Always charge concrete step calls for inspecting rules."""
from pathlib import Path
import csv,sys,argparse,tempfile
from collections import Counter
from collect import R,T,G,ROOT,run
from probe_train import H,STUDY,VARIANTS
from exam import cases,verify_driver,FIELDS
CARDS=('parent','rebuild',*VARIANTS,'fixed')
ALL=(*CARDS,'legacy','cache','graph')
RAW={'legacy':20,'cache':0,'graph':21}

def reference(card,x):
    node=0;paid=False
    for _ in range(3):
        p=2+4*node
        i,v=int(card[p:p+2]),int(card[p+2:p+4])
        if i==99: return v, (x[0]*x[1] if paid else 0)
        paid|=i>=5
        node=node*2+1+(x[i]>v)
    raise ValueError('missing leaf')

def decode(text,mem):
    lines=iter(text.splitlines())
    tag,score,limits=next(lines).split()
    assert tag=='answer' and int(score)<=65
    answers={}
    for label in ('original','corner'):
        tag,mask,t,*values=next(lines).split()
        x=list(map(int,values))
        assert tag==label and len(x)==21 and max(x)<=64 and int(t)==x[2] and mask.count('1')==x[1]
        picks={}
        for name in CARDS:
            tag,k,cost=next(lines).split()
            picks[name]=(int(k),int(cost))
            assert tag=='choice' and reference(mem[name],x)==picks[name],(name,x,picks[name])
        for name,i in RAW.items(): picks[name]=(i,0)
        trials=[]; retry=[]
        for k in range(26):
            tag,method,q,*fields=next(lines).split()
            assert tag=='trial' and k==int(method) and int(q) in (66,int(score))
            if q=='66':retry.append(k)
            trials.append(tuple(map(int,fields)))
        assert 20 not in retry
        for k in retry:trials[k]=tuple(x+y for x,y in zip(trials[k],trials[20]))
        answers[label]=(mask,int(t),picks,trials,retry,x)
    assert next(lines,None) is None
    return int(score),int(limits),answers

def charged(view,name):
    k,probe=view[2][name]
    e,v,s,h,b=view[3][k]
    return e+2*probe,v+probe,s,h+probe,b,probe,int(k in view[4])

def loss(view,name):
    return charged(view,name)[0]-min(c[0] for i,c in enumerate(view[3]) if i!=20)

def table(rows,tag):
    eligible=[r for r in rows if r[2]!=65 and r[-1]['original'][:2]!=r[-1]['corner'][:2]]
    print(tag,len(rows),'infeasible',sum(r[2]==65 for r in rows),'unknown probes',sum(r[3] for r in rows),'comparable',len(eligible))
    for which,cohort in [('original',rows),('corner',eligible)]:
        print(which,'cost checks expansions calls budget probes retries lower/equal/higher_vs_originals')
        for method in ALL:
            bills=[charged(r[-1][which],method) for r in cohort]
            deltas=[c[0]-charged(r[-1][which],'originals')[0] for r,c in zip(cohort,bills)]
            print(method,*map(sum,zip(*bills)),sum(x<0 for x in deltas),deltas.count(0),sum(x>0 for x in deltas))
    print('method, changed at endpoints, paired max regret (feasible changed problems)')
    for method in CARDS:
        changes=regrets=0
        for *_,r in eligible:
            a,b=r.values()
            changes+=int(a[2][method][0]!=b[2][method][0])
            regrets+=max(loss(a,method),loss(b,method))
        print(method,changes,regrets)
    print('paired choices',dict(sorted(Counter(r[-1]['original'][2]['paired'][0] for r in rows).items())),flush=True)

def main(out,inputs,course):
    mem={m:((course if m in VARIANTS else R/'study')/(m+'.mem')).read_text().strip() for m in CARDS}
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    with tempfile.TemporaryDirectory(prefix='gb-new-') as tmp,(out/'trials.tsv').open('x') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(('family','index','score','view','mask','time',*('x'+str(i) for i in range(21)),*CARDS,*('probe_'+s for s in CARDS),'method','retry',*FIELDS))
        for name,model,params in sorted(cases(inputs)):
            app=Path(tmp)/name; raw=Path(tmp)/(name+'raw')
            run('sh',H,'audit',app,model)
            run(G,'practice','--report',raw,model)
            subset=[]
            for i,args in enumerate(params):
                q,unknown,views=decode(run(app,*args,stdin='\n'.join(mem.values())+'\n'),mem)
                verify_driver(raw,args,q,views['original'][:5])
                subset.append((name,i,q,unknown,views))
                for tag,(mask,t,picks,costs,retry,x) in views.items():
                    for k,c in enumerate(costs):
                        w.writerow((name,i,q,tag,mask,t,*x,*(picks[m][0] for m in CARDS),*(picks[m][1] for m in CARDS),k,int(k in retry),*c))
            table(subset,name);rows.extend(subset)
    assert rows
    table(rows,'all')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('--inputs',type=Path,default=T/'sealed')
    p.add_argument('--course',type=Path,default=STUDY)
    args=p.parse_args()
    main(args.out,args.inputs,args.course)
