"""Censored transmission. All lineages use the same readout budget and target instruments."""
from run import *
from collections import Counter
MODES=('reset','partial','full','shuffle','no_values','copy')
def show_once(student,proposals,tasks):
    result=[]
    with sp.Popen([student],stdin=sp.PIPE,stdout=sp.PIPE) as p:
        for program in proposals:
            observed=list(map(int,send(p,bytes(program).hex().encode()).split()))
            assert len(observed)==len(set(observed))==24
            readouts=[];grades=[]
            for kind,truth in tasks:
                views=bytes(truth[x] for x in observed)
                rule=send(p,views);pred=interpret(rule)
                grade='pass' if pred==truth else 'none' if pred is None else 'wrong'
                grades.append((grade,rule.decode()));readouts.append(views.decode())
            p.stdin.write(b'.\n')
            hist=readouts[0]
            trace=[[observed[i-1],hist[i-1],program[i],hist[i]]for i in range(1,24)]
            assert all(a^b==observed[j+1] for j,(a,_,b,_) in enumerate(trace))
            c=Counter(x[0] for x in grades)
            coverage=sum(len({x&m for x in observed})==16 for m in range(256) if m.bit_count()==4)
            result.append((trace,grades,(c['pass'],-c['wrong'],coverage)))
        p.stdin.close();assert p.wait()==0
    return result
def censor(trace,mode,seed):
    rng=random.Random(seed)
    if mode=='reset':return []
    if mode=='full':return trace
    ids=[v+i for i,v in enumerate(sorted(rng.sample(range(18),6)))]
    rng.shuffle(ids)
    assert min(abs(a-b) for a in ids for b in ids if a!=b)>=2
    pieces=[trace[i].copy() for i in ids]
    if mode=='shuffle':
        effects=[v[2:] for v in pieces]
        shift=rng.randrange(1,len(pieces))
        for i,v in enumerate(pieces):v[2:]=effects[(i+shift)%len(pieces)]
    if mode=='no_values':
        for v in pieces:v[1]=v[3]='?'
    return pieces
def newborn(fragments,seed):
    # Agent cannot import the parent process, its modules, state or programs.
    with __import__('tempfile').TemporaryDirectory() as where:
        return json.loads(sp.check_output([sys.executable,'-IBS',T/'reconstruct.py'],cwd=where,
            input=json.dumps([fragments,seed]),text=True,env={'PATH':'/usr/bin:/bin'}))
def exclude():
    used=set();kinds=['table']*48+['pair']*24+['mux']*24+['weight']*24+['dense']*24
    for seed,num,g in [(59334,2,8),(630810,6,16)]:
        for c in range(num):
            for i in range(g):cases(seed+18031*c+i,['table']*12,12,used)
        cases(573074 if num==2 else 845351,kinds,144,used)
    cases(7965221,kinds,144,used)
    return used,kinds
def experiment(student,out):
    out.mkdir();used,kinds=exclude();start=costs()
    exams={};groups={}
    for c in range(6):
        exams[c]=[cases(821553+c*10831+i,['table']*8,8,used) for i in range(17)]
    with (out/'transmission.jsonl').open('w') as trace,(out/'training.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow('chain mode generation candidate pass wrong coverage chosen'.split())
        for c in range(6):
            for mode in MODES:
                handoff=[]
                for i in range(17):
                    # Seed is independent of the previous generation and shared by all arms.
                    seed=7219312+6349*c+i
                    programs=newborn(handoff,seed)
                    runs=show_once(student,programs,exams[c][i])
                    idx=max(range(8),key=lambda j:runs[j][2]) if i and mode!='copy' else 0
                    for j,(_,_,(n,b,k)) in enumerate(runs):w.writerow([c,mode,i,j,n,-b,k,int(j==idx)])
                    if i in (0,1,4,8,16):groups[c,mode,i]=programs[idx]
                    capture=runs[idx][0]
                    handoff=censor(capture,mode,95170+4217*c+i)
                    # This audit record belongs to the supervisor. It never enters the next process.
                    print(json.dumps([c,mode,i,seed,idx,capture,handoff],separators=(',',':')),file=trace)
            print('finished lineage',c,flush=True)
    train_cpu=costs()-start
    tests=cases(5071826,kinds,144,used)
    (out/'held.txt').write_bytes(b''.join(k.encode()+b' '+v+b'\n' for k,v in tests))
    with (out/'outcomes.csv').open('w') as f,(out/'summary.csv').open('w') as h:
        w=csv.writer(f,lineterminator='\n');w.writerow('chain mode generation task family status prediction'.split())
        summary=csv.writer(h,lineterminator='\n');summary.writerow('chain mode generation pass wrong none coverage'.split())
        for (c,mode,i),prog in groups.items():
            _,answers,(n,b,k)=show_once(student,[prog],tests)[0]
            w.writerows((c,mode,i,j,tests[j][0],*ans) for j,ans in enumerate(answers))
            summary.writerow([c,mode,i,n,-b,144-n+b,k])
    (out/'time.log').write_text(f'training_cpu_s {train_cpu:.3f} total_cpu_s {costs()-start:.3f}\n')
    rows=list(csv.DictReader((out/'summary.csv').open()))
    for a in MODES:
        print(a,[(k,sum(int(r['pass']) for r in rows if r['generation']==str(k) and r['mode']==a)) for k in (0,1,4,8,16)],flush=True)
if __name__=='__main__':experiment(Path(sys.argv[2]).resolve(),Path(sys.argv[1]).resolve())
