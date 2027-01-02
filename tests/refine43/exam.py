"""Locked external exam. Native selectors commit before cold costs are read."""
import argparse,csv,tempfile
from pathlib import Path
from collections import Counter
from collect import R,T,G,ROOT,BUILD,run
CARDS=('parent','rebuild','noaction','augment','flips','repeat','fixed')
FIXED=(0,15,21)
FIELDS=('estimate','checks','expanded','step','budget')
VIEWS=('original','corner','directed')

def cases(folder):
    for group in folder.iterdir():
        if group.is_dir() and (group/'cases.tsv').exists():
            args=[s.split('\t') for s in (group/'cases.tsv').read_text().splitlines() if s]
            yield group.name,group/'model.boy',args

def read(text):
    lines=iter(text.splitlines())
    tag,q,limit=next(lines).split()
    assert tag=='score' and 0<=int(q)<=65
    tag,*flags=next(lines).split()
    assert tag=='switches' and len(flags)==len(CARDS)
    views={}
    for name in VIEWS:
        tag,mask,t,*picks=next(lines).split()
        assert tag==name and len(picks)==len(CARDS)
        choices=dict(zip(CARDS,map(int,picks)))
        assert choices['fixed']==15 and 20 not in choices.values()
        assert '1' in mask and set(mask)<=set('01')
        costs=[]; retry=[]
        for k in range(26):
            tag,a,result,*values=next(lines).split()
            assert tag=='trial' and int(a)==k and int(result) in (int(q),66)
            if int(result)==66: retry.append(k)
            assert len(values)==len(FIELDS)
            costs.append(tuple(map(int,values)))
        assert 20 not in retry,'unresolved baseline'
        for k in retry: costs[k]=tuple(x+y for x,y in zip(costs[k],costs[20]))
        views[name]=(mask,int(t),choices,costs,retry)
    assert next(lines,None)==None
    return int(q),int(limit),dict(zip(CARDS,map(int,flags))),views

def verify_driver(teacher,args,q,view):
    lines=run(teacher,*args).splitlines()
    assert len(lines)==26
    for k,line in enumerate(lines):
        j,out,v,e,s,_,w,r,h,seeds,*rest=map(int,line.split())
        assert j==k and out in (q,66)
        if out!=66: assert view[3][k]==(v+e+s+r+h+seeds,v,e,s,w)
        else: assert k in view[4]

def totals(items,title):
    print(title,len(items),'infeasible',sum(r[2]==65 for r in items),'probe_unknown',sum(r[3] for r in items))
    for view in VIEWS:
        eligible=[r for r in items if view=='original' or
                  (r[2]!=65 and r[-1][view][:2]!=r[-1]['original'][:2])]
        print('view',view,len(eligible))
        if not eligible: continue
        print('name estimate checks expanded step budget retries lower/equal/higher_than_parent')
        for name in [*CARDS,20,0,21]:
            sums=[0]*len(FIELDS)
            deltas=[];retry=0
            for *_,views in eligible:
                m,t,choices,costs,limits=views[view]
                k=choices.get(name,name)
                for i,val in enumerate(costs[k]): sums[i]+=val
                retry+=k in limits
                deltas.append(costs[k][0]-costs[choices['parent']][0])
            print(name,*sums,retry,sum(x<0 for x in deltas),deltas.count(0),sum(x>0 for x in deltas))
    print('feasible only: name any_switch paired_max_regret')
    for name in CARDS:
        switches=regret=0
        for group,i,q,_,flags,views in items:
            if q==65:continue
            switches+=flags[name]
            losses=[]
            for tag in ('original','corner'):
                _,_,p,c,_=views[tag]
                losses.append(c[p[name]][0]-min(x[0] for k,x in enumerate(c) if k!=20))
            regret+=max(losses)
        print(name,switches,regret)
    print('chosen',Counter(r[-1]['original'][2]['rebuild'] for r in items),flush=True)

def main(out,folder,course):
    out.mkdir(exist_ok=True,parents=True)
    cards=''.join((course/(name+'.mem')).read_text() for name in CARDS)
    rows=[]
    with tempfile.TemporaryDirectory(prefix='gb-held-') as tmp,(out/'trials.tsv').open('x') as outstream:
        w=csv.writer(outstream,delimiter='\t',lineterminator='\n')
        w.writerow(('group','index','score','view','mask','time',*CARDS,*('switch_'+name for name in CARDS),'method','retry',*FIELDS))
        for name,spec,inputs in sorted(cases(folder)):
            exe=Path(tmp)/name; teacher=Path(tmp)/(name+'Ref')
            run('sh',BUILD,'exam',exe,spec)
            run(G,'practice','--report',teacher,spec)
            subset=[]
            for i,args in enumerate(inputs):
                text=run(exe,*args,stdin=cards,timeout=60)
                q,unknown,flags,views=read(text)
                verify_driver(teacher,args,q,views['original'])
                subset.append((name,i,q,unknown,flags,views))
                for tag,(mask,t,choices,costs,retry) in views.items():
                    for k,numbers in enumerate(costs):
                        w.writerow((name,i,q,tag,mask,t,*choices.values(),*flags.values(),k,int(k in retry),*numbers))
            totals(subset,name); rows.extend(subset)
    assert rows
    totals(rows,'all')

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('out',type=Path)
    a.add_argument('--folder',type=Path,default=T/'held')
    a.add_argument('--course',type=Path,default=R/'study')
    x=a.parse_args()
    main(x.out,x.folder,x.course)
