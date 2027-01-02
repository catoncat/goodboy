"""Run frozen policies. Judges receive no policy, policies see no answers."""
from pathlib import Path
import csv, time, statistics, subprocess, sys, resource
from proof import accepts, prove

if not __debug__: raise SystemExit('enable assertions')
root,exe,out,course=map(lambda x:Path(x).resolve(),sys.argv[1:5])
groups=sys.argv[5:] or ['held1','held2','freshA','freshB']
here=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'tests/experience43'))
from judge import reference

out.mkdir(parents=True,exist_ok=True)
def run(args,lines,cmd=exe):
    inp=('\n'.join(lines)+'\n').encode()
    data=subprocess.check_output([cmd,*map(str,args)],input=inp,timeout=120)
    result=data.decode().splitlines()
    assert len(result)==len(lines),(args,len(result),len(lines))
    return result

def open_csv(name,fields):
    f=open(out/(name+'.csv'),'w',newline='')
    wr=csv.writer(f,lineterminator='\n')
    wr.writerow(fields.split())
    return f,wr
def read(path):return path.read_text().splitlines()

def policies():
    mem=read(course)
    ch=next(list(map(int,row.split()[1:])) for row in mem if row.startswith('choose '))
    def const(k):return (0,0,k,k)
    rules={'empty':const(0),'prior':const(ch[0]),'simple':const(ch[1]),
           'votes':const(ch[3]),'merged':const(ch[1]%289+289)}
    for row in mem:
        if row.startswith('gate '):
            i,e,t,x,y,flips,total=map(int,row.split()[1:])
            rules['g'+str(i)]=(e,t,x,y)
    e,t,x,y=rules['g4']
    rules['unmerge']=(e,t,x%289,y%289)
    assert ch[0]==124 and len(rules)==11
    return rules

def trial(policy,cap,lines):
    answer=[]
    for line in run((*policy,cap),lines):
        code,word,reads,tries,rounds,trace=line.split()
        assert 0<=int(reads)<=cap and int(code) in policy[2:]
        answer.append((int(code),word,int(reads),int(tries),int(rounds),trace))
    return answer

def judge_case(line,expected):
    r=reference(line)
    if r=='?':
        # Unbounded in depth, bounded by a separate state limit. Keep only
        # constrained starting rows and recheck the whole image jointly.
        n,m,*v=map(int,line.split())
        a=[(i,t) for i,t in enumerate(v[-n:]) if t<n]
        if not a:return '_'
        start=bytes(x for x,_ in a); end=bytes(t for _,t in a)
        seen={start};todo=[(start,'')]
        tables=[bytes(v[i*n:(i+1)*n]).ljust(256,b'\0') for i in range(m)]
        for state,word in todo:
            if state==end:return word or '_'
            for i,table in enumerate(tables):
                new=state.translate(table)
                if new not in seen:
                    seen.add(new);todo.append((new,word+chr(97+i)))
                    if len(seen)>300000:raise RuntimeError('independent check capacity')
        r='-'
    return r

def evaluate():
    labels=[];base=[];student=[];supplied=[]
    for group in groups:
        folder=here/group
        if group=='course':
            xs=read(root/'tests/experience43/course.txt')
            ys=[reference(x) for x in xs];ds=xs
        elif group=='dev':
            xs=sum((read(root/f'tests/experience43/exam-{c}.txt')for c in 'cd'),[])
            ys=read(root/'tests/experience43/verified.txt');ds=xs
        else:
            xs=read(folder/'cases.txt');ys=read(folder/'answers.txt')
            if group.startswith('held'):
                ds=run([here/'perturb/make.py'],xs,cmd=sys.executable)
            else:ds=read(folder/'pairs.txt')
        assert len(xs)==len(ys)==len(ds)
        for i,(x,y) in enumerate(zip(xs,ys),1):
            assert y!='?' and y==judge_case(x,y),(group,i,y,reference(x))
            if y!='-':assert accepts(x,y)
            labels.append((group,i))
        base+=xs;student+=ds;supplied+=ys
    if not base:raise RuntimeError('empty')
    variants={'original':base,'structure':run(['edit',64],base),
              'labels':run(['rename',314159],base)}
    if groups[0] not in ['dev','course']:variants['other']=student
    eqs={}
    fp,pw=open_csv('proofs','group id variant status work different')
    for variant,lines in variants.items():
        eqs[variant]=[]
        for (group,i),x,y,goal in zip(labels,base,lines,supplied):
            verdict,work=prove(x,y)
            pw.writerow([group,i,variant,verdict,work,int(x.split()!=y.split())])
            if verdict!='=':
                assert verdict=='?',(group,i,variant,verdict)
                assert judge_case(y,goal)==goal
            eqs[variant].append(verdict=='=')
    fp.close()
    rules=policies()
    fm,mw=open_csv('trials','group id variant cap policy chosen expected actual reads expansions rounds trace')
    ft,tw=open_csv('summary','group variant cap policy n correct reads expansions changed_choice changed_work cert_both gain_prior loss_prior gain_simple loss_simple gain_g0 loss_g0')
    for cap in (50000,2000000):
        for variant,lines in variants.items():
            answers={key:trial(rule,cap,lines) for key,rule in rules.items()}
            if variant=='original':orig=answers
            for name,results in answers.items():
                for (group,i),line,want,rec in zip(labels,lines,supplied,results):
                    code,word,cost,attempts,rounds,trace=rec
                    mw.writerow([group,i,variant,cap,name,code,want,word,cost,attempts,rounds,trace])
                    assert word in ('?',want),(group,i,variant,cap,name,rec,want)
                    if word not in ('-','?'):assert accepts(line,word)
                for g in [*groups,'ALL']:
                    ix=[i for i,(group,_) in enumerate(labels) if g=='ALL' or g==group]
                    solved={i for i in ix if results[i][1]!='?'}
                    def number(j):return sum(results[i][j] for i in ix)
                    def changed(sel):return sum(results[i][sel]!=orig[name][i][sel] for i in ix)
                    both=sum(eqs[variant][i] and orig[name][i][1]!='?' for i in solved)
                    diff=[]
                    for k in ['prior','simple','g0']:
                        old={i for i in ix if answers[k][i][1]!='?'}
                        diff.extend([len(solved-old),len(old-solved)])
                    tw.writerow([g,variant,cap,name,len(ix),len(solved),number(2),number(3),changed(0),changed(slice(3,5)),both,*diff])
    fm.close();ft.close()
    # Solve a fixed panel repeatedly in one fresh process, no training or
    # editing in the timing path. Include startup, serialization, and output.
    if groups[0] not in ['course','dev']:
        f,tm=open_csv('timing','cap run policy instances wall_ms cpu_ms')
        for cap in (50000,2000000):
            for r in range(5):
                names=list(rules)
                if r%2:names.reverse()
                for k in names[(3*r)%len(names):]+names[:(3*r)%len(names)]:
                    start=time.perf_counter_ns();before=resource.getrusage(resource.RUSAGE_CHILDREN)
                    run((*rules[k],cap),base*4)
                    after=resource.getrusage(resource.RUSAGE_CHILDREN)
                    tm.writerow([cap,r,k,len(base)*4,round((time.perf_counter_ns()-start)/1e6,4),round(1000*(after.ru_utime+after.ru_stime-before.ru_stime-before.ru_utime),4)])
        f.close()
    print(groups,'tasks',len(labels),'all-word certs',[(k,sum(e))for k,e in eqs.items()])
if __name__=='__main__':evaluate()
