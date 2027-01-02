"""Run each candidate as a cold Goodboy search, with public model parameters.
The chosen strategy is read from the actual frozen decision program. We also
compare all fixed strategies. The evaluator never selects the fastest answer.
"""
from pathlib import Path
import argparse, csv, os, subprocess, sys, tempfile
from train import run, G, ROOT, TEST
F=ROOT/'evidence/practice43'
FIRST=('pressure','silent','fair','holdA','holdB')
SECOND=('confirm1','confirm2','confirm3')
METRICS=('visits','expansions','steps','nodes','work','ranked','hits')

def groups(folder,names):
    for name in names:
        base=TEST/folder/name
        lines=[l.split('\t') for l in (base/'cases.tsv').read_text().splitlines() if l]
        offset=2 if name in ('holdA','holdB') else 0
        yield name,base/'model.boy',[l[offset:] for l in lines]

def report(d,name,model,cases,memories,version=91):
    src=d/(name+'Info.boy')
    lib=G.with_name('action.boy')
    exp=G.with_name('experience.boy')
    program=run(G.with_name('goodboy-cc'),'--experience-shape',lib,model)
    program+='fn main() -> int {\n let c=ap_new(problem()); let rt=ap_initial(c); if rt!=1u { panic("bad root"); }\n'
    for m in memories:
        assert m.isascii() and m.isdigit() and len(m)==30
        program+=f' c.count[0u].inspected=0u; print(show(ap_select(c,1u,"{m}"))+" "+show(c.count[0u].inspected));\n'
        if m.startswith('92'):
            program+=f' if ap_select(c,1u,"{m}")!=ap_choose(ap_features(c,1u,""),"{m}") {{ panic("early decision disagreement"); }}\n' 
    program+=' return ap_train(true,'+str(version)+'u);\n}\n'
    src.write_text(program)
    app=d/name
    run(G,'release',app,lib,exp,src,model)
    for i,args in enumerate(cases):
        lines=run(app,*args).splitlines()
        choices=[]
        charges=[]
        for line in lines[:len(memories)]:
            choice,charge=map(int,line.split())
            choices.append(choice)
            charges.append(charge)
        trials=[list(map(int,s.split())) for s in lines[len(memories):]]
        assert [r[0] for r in trials]==list(range(26 if version==93 else 21))
        valid={r[1] for r in trials if r[1]!=66}
        assert len(valid)<=1,(name,i,valid)
        if trials[20][1]==66:
            raise ValueError(f'{name} case {i}: reference exhausted, cannot rank unresolved results')
        data=[]
        for k,outcome,*cost in trials:
            if outcome==66 and k!=20:
                cost=[x+y for x,y in zip(cost,trials[20][2:])]
            data.append(cost)
        yield name,i,choices,valid.pop(),charges,[r[0] for r in trials if r[1]==66],data

def totals(rows,ids,field):
    return sum(x[-1][k][field] for x,k in zip(rows,ids))

def table(rows):
    n=len(rows)
    ids=[[i]*n for i in range(21)]
    best=min(range(20),key=lambda i:totals(rows,ids[i],1))
    picks=[(str(i),ids[i]) for i in [20,0,5,10,15,16]]
    picks+= [('best='+str(best),ids[best]),('shuffled',[r[2][1] for r in rows]),('learned',[r[2][0] for r in rows])]
    for title,p in picks:
        t=[totals(rows,p,f) for f in (1,0,2,4)]
        if title in ('shuffled','learned'):
            fee=sum(r[4][int(title=='shuffled')] for r in rows)
            t[1]+=fee
            t[2]+=fee
        changes=[r[-1][k][1]-r[-1][0][1] for r,k in zip(rows,p)]
        print('%11s'%title,*t,'w/d/l',sum(x<0 for x in changes),changes.count(0),sum(x>0 for x in changes),'unknown',sum(k in r[-2] for r,k in zip(rows,p)))
    print('chosen',{k:p.count(k) for k in sorted(set(p))},flush=True)

def evaluate(dest,course,folder,names):
    memories=[(course/m).read_text().strip() for m in ['course.mem','shuffled.mem']]
    records=[]
    dest.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(prefix='gb-experience-') as tmp, (dest/'trials.tsv').open('x') as out:
        writer=csv.writer(out,delimiter='\t',lineterminator='\n')
        writer.writerow(('family','index','learned','shuffled','optimum','learned_probes','shuffled_probes','method','exhausted',*METRICS))
        for name,model,cases in groups(folder,names):
            rows=list(report(Path(tmp),name,model,cases,memories))
            for nm,i,choices,opt,fees,unknown,trials in rows:
                for k,row in enumerate(trials):
                    writer.writerow((nm,i,*choices,opt,*fees,k,int(k in unknown),*row))
            records.extend(rows)
            print(name,len(rows),'no guarantee',sum(r[3]==65 for r in rows))
            table(rows)
    print('all',len(records),'no guarantee',sum(r[3]==65 for r in records))
    table(records)

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('dest',type=Path)
    a.add_argument('--course',type=Path,default=F)
    a.add_argument('--confirm',action='store_true')
    args=a.parse_args()
    evaluate(args.dest,args.course,'confirm' if args.confirm else 'first',SECOND if args.confirm else FIRST)
