"""Second, post-failure experiment. Teachers run only on old lessons."""
import sys,csv,subprocess,time,resource,statistics
from pathlib import Path
from collections import Counter
if not __debug__:raise SystemExit('enable assertions')
root,model,rebuild,old,latest,out=map(lambda x:Path(x).resolve(),sys.argv[1:7])
sys.path.insert(0,str(root/'tests/experience43'))
from judge import reference,replay
from proof import prove
here=Path(__file__).resolve().parent
out.mkdir(exist_ok=True,parents=True)
data=lambda p:p.read_text().splitlines()
def invoke(p,args,lines):
    records=subprocess.check_output([p,*map(str,args)],input=('\n'.join(lines)+'\n').encode(),timeout=90).decode().splitlines()
    assert len(records)==len(lines)
    return records
def csvfile(name,fields):
    f=open(out/(name+'.csv'),'w',newline='')
    w=csv.writer(f,lineterminator='\n')
    w.writerow(fields.split())
    return f,w
def named(k):return (0,0,k,k)
policies={'empty':named(0),'old':named(124),'simple':named(167),'merged':named(456)}
for line in data(old):
    if line.startswith('gate '):
        rec=line.split()
        if rec[1] in {'0','1','4'}:policies['g'+rec[1]]=tuple(map(int,rec[2:6]))
for line in data(latest):
    if line.startswith('policy '):
        rec=line.split();policies['r'+rec[1]]=tuple(map(int,rec[2:6]))
assert len(policies)==11

def run(rule,cap,lines):
    out=[]
    for row in invoke(model,(*rule,cap),lines):
        k,word,cost,t,calls,trace=row.split()
        assert int(k) in rule[2:] and 0<=int(cost)<=cap
        out.append((int(k),word,int(cost),int(t),int(calls),trace))
    return out

def verify(a,b,gold):
    assert gold!='?' and reference(a)==gold
    cert,cost=prove(a,b)
    assert cert in ('=','?'),cert
    ref=reference(b)
    assert ref==gold or (cert=='=' and ref=='?'),(cert,ref,gold)
    if gold!='-':assert replay(a,gold) and replay(b,gold)
    return cert,cost,ref

m=[];labels=[];cases=[];twins=[];targets=[]
course=data(root/'tests/experience43/course.txt')
def add(g,src,alt,answers):
    assert len(src)==len(alt)==len(answers)
    for j,(x,y,a) in enumerate(zip(src,alt,answers),1):
        labels.append((g,j));cases.append(x);twins.append(y);targets.append(a)
        m.append(verify(x,y,a))
groups=sys.argv[7:] or ['finalA','finalB','finalC']
for g in groups:
    if g in ('g4','r3'):
        a=invoke(rebuild,('attack',*policies[g][:2]),course)
        add(g,course,a,[reference(x)for x in course])
        (out/(g+'.txt')).write_text('\n'.join(a)+'\n')
    else:
        p=here/g
        add(g,data(p/'cases.txt'),data(p/'pairs.txt'),data(p/'answers.txt'))
f,w=csvfile('proofs','group id equal work second_reference changed')
for loc,r,x,y in zip(labels,m,cases,twins):
    w.writerow([*loc,*r,int(x.split()!=y.split())])
f.close()
print(groups,len(labels),'exact identical-language certificates',Counter(q[0]for q in m))
f,w=csvfile('trials','cap group id name target input chosen answer reads expansions rounds trace')
s,sw=csvfile('summary','cap group name n original fixed revised both reads0 reads_fixed reads_new switches saved lost cheaper dearer delta_from_switch add_old drop_old add_simple drop_simple add_g4 drop_g4 add_r0 drop_r0 add_r1 drop_r1')
for cap in (50000,2000000):
    trial={}
    for k,rule in policies.items():
        base=run(rule,cap,cases)
        edit=run(rule,cap,twins)
        fixed=list(edit)
        for arm in set(rule[2:]):
            ix=[i for i,(x,y)in enumerate(zip(base,edit))if x[0]!=y[0] and x[0]==arm]
            if ix:
                for i,item in zip(ix,run(named(arm),cap,[twins[i] for i in ix])):
                    fixed[i]=item
        for i,((g,j),target) in enumerate(zip(labels,targets)):
            for name,t in [('orig',base[i]),('fixed',fixed[i]),('edit',edit[i])]:
                assert t[1]in ('?',target),(g,j,name,k,t,target)
                w.writerow([cap,g,j,k,target,name,*t])
            assert fixed[i][0]==base[i][0]
        trial[k]=base,fixed,edit
    for group in groups+['ALL']:
        ix=[i for i,(g,j)in enumerate(labels) if group=='ALL' or g==group]
        def solved(q):return {i for i in ix if q[i][1]!='?'}
        for k,(a,b,c) in trial.items():
            x,y,z=map(solved,(a,b,c))
            deltas=[]
            for ctrl in ['old','simple','g4','r0','r1']:
                other=solved(trial[ctrl][0])
                deltas.extend((len(x-other),len(other-x)))
            cost=lambda q:sum(q[i][2] for i in ix)
            sw.writerow([cap,group,k,len(ix),len(x),len(y),len(z),len(x&z),cost(a),cost(b),cost(c),
                         sum(b[i][0]!=c[i][0]for i in ix),len(z-y),len(y-z),
                         sum(c[i][2]<b[i][2]for i in ix),sum(c[i][2]>b[i][2]for i in ix),
                         cost(c)-cost(b),*deltas])
f.close();s.close()
if groups[0].startswith('final'):
    f,w=csvfile('timing','cap round name n wall_ms cpu_ms')
    for cap in (50000,2000000):
        for r in range(5):
            names=list(policies)
            if r%2:names.reverse()
            for k in names[(3*r)%len(names):]+names[:(3*r)%len(names)]:
                start=time.perf_counter_ns();before=resource.getrusage(resource.RUSAGE_CHILDREN)
                invoke(model,(*policies[k],cap),cases*4)
                after=resource.getrusage(resource.RUSAGE_CHILDREN)
                w.writerow([cap,r,k,4*len(cases),round((time.perf_counter_ns()-start)/1e6,4),round((after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)*1000,4)])
    f.close()
