"""Read the learner's own history. No reranking or feedback from evaluation."""
from pathlib import Path
import sys, csv, subprocess
from collections import Counter
from proof import prove
if not __debug__:raise SystemExit('enable assertions')
root,model,teacher,folder,out=map(lambda x:Path(x).resolve(),sys.argv[1:6])
here=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'tests/experience43'))
from judge import reference,replay
def read(p):return p.read_text().splitlines()
def run(p,args,lines):
    r=subprocess.check_output([p,*map(str,args)],input=('\n'.join(lines)+'\n').encode(),timeout=90).decode().splitlines()
    assert len(r)==len(lines)
    return r
def table(name,fields):
    f=open(out/(name+'.csv'),'w',newline='')
    w=csv.writer(f,lineterminator='\n');w.writerow(fields.split())
    return f,w
out.mkdir(exist_ok=True,parents=True)
policies={'index':(0,0,0,0),'prior':(0,0,124,124)}
attacks={}
for mode in ('keep','forget'):
    rows=read(folder/(mode+'.txt'))
    for row in rows:
        parts=row.split()
        if parts[0]!='round':continue
        i=int(parts[1])
        old=tuple(map(int,parts[2:6]));new=tuple(map(int,parts[-5:-1]))
        if mode=='keep' and i==0:policies['anchor']=old
        if i>=3:attacks[mode+str(i)]=old
        policies[mode+str(i)]=new
    policies[mode]=new;attacks[mode+'-next']=new
core=['index','prior','anchor','keep0','keep2','keep','forget']
def compare(group,x,y,gold,cap,rule):
    lines=run(model,(*rule,cap),x+y)
    data=[]
    for i,line in enumerate(lines):
        idx=i%len(x)
        choice,word,reads,steps,calls,trace=line.split()
        assert 0<=int(reads)<=cap and word in ('?',gold[idx]),(group,idx,rule,word,gold[idx])
        data.append((int(choice),word,int(reads),int(steps),int(calls),trace))
    return data[:len(x)],data[len(x):]

if sys.argv[6:] == ['history']:
    base=read(root/'tests/experience43/course.txt')
    answer=list(map(reference,base));assert '?'not in answer
    f,w=table('envelope','panel trained attacker_key threshold checked unknown strategy n solved reads vs_anchor')
    pool={};sums=Counter()
    for name,rule in attacks.items():
        if rule[:2] in pool:
            print('same attack',name,pool[rule[:2]]);continue
        pool[rule[:2]]=name
        other=run(teacher,['attack',*rule[:2]],base)
        checks=Counter(prove(a,b)[0]for a,b in zip(base,other))
        assert set(checks)<=set('=?')
        for i,(a,b)in enumerate(zip(base,other)):
            if checks['?'] and prove(a,b)[0]=='?':assert reference(b)==answer[i]
        cache={}
        for key in ['anchor',*[k for k in policies if k!='anchor']]:
            option=policies[key]
            if option not in cache:
                a,b=compare(name,base,other,answer,2000000,option)
                cache[option]=sum(r[1]!='?' for r in b),sum(r[2] for r in b)
            ns,work=cache[option]
            if key=='anchor':baseline=work
            train=int(not name.endswith('next'))
            w.writerow([name,train,*rule[:2],checks['='],checks['?'],key,len(base),ns,work,work-baseline])
            if train and key in core:sums[key]+=work
    f.close();print('distinct historical and fresh attacks',len(pool),'history reads',sums)
else:
    groups=sys.argv[6:]
    f,w=table('pairs','group id proof effort')
    ft,wt=table('answers','group id cap mode policy chosen answer reads steps calls trace')
    fs,ws=table('comparison','group cap policy n correct0 correct1 both reads0 reads1 changes add_prior drop_prior add_forget drop_forget')
    for g in groups:
        a=read(here/g/'cases.txt');b=read(here/g/'pairs.txt');gold=read(here/g/'answers.txt')
        assert len(a)==len(b)==len(gold)
        for i,(x,y,target) in enumerate(zip(a,b,gold),1):
            verdict,cost=prove(x,y)
            assert verdict in ('=','?') and reference(x)==target!='?'
            alt=reference(y)
            assert alt==target or (alt=='?' and verdict=='=')
            if target!='-':assert replay(x,target) and replay(y,target)
            w.writerow([g,i,verdict,cost])
        for cap in [50000,2000000]:
            results={k:compare(g,a,b,gold,cap,policies[k]) for k in core}
            def solved(k,j):return {i for i,it in enumerate(results[k][j]) if it[1]!='?'}
            for k,(x,y) in results.items():
                p,q=solved(k,0),solved(k,1)
                prior,forget=solved('prior',0),solved('forget',0)
                ws.writerow([g,cap,k,len(a),len(p),len(q),len(p&q),sum(t[2]for t in x),sum(t[2]for t in y),sum(t[0]!=u[0] for t,u in zip(x,y)),len(p-prior),len(prior-p),len(p-forget),len(forget-p)])
                for mode,rs in enumerate((x,y)):
                    for i,r in enumerate(rs,1):wt.writerow([g,i,cap,mode,k,*r])
    fs.close();ft.close();f.close()
