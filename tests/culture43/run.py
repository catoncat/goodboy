"""Cultural transmission of experimental procedures. No held-out answer in a student."""
import csv,sys,subprocess as sp,random,itertools,hashlib,statistics,json,time,resource
from pathlib import Path
T=Path(__file__).resolve().parent;R=T.parents[1];E=R/'evidence/culture43'
def problem(r,kind):
    k={'table':3,'mux':4,'weight':4,'pair':2,'dense':5}[kind]
    cols=r.sample(range(8),k)
    vals=r.choices(range(4),k=1<<k)
    if kind=='mux':
        leaf=r.sample(range(4),4)
        vals=[leaf[(x&1)*2+((x>>(2 if x&1 else 1))&1)]^(x>>3) for x in range(16)]
    if kind=='weight':
        m=r.randrange(16);p=r.sample(range(4),4)
        vals=[p[((x^m).bit_count())%4] for x in range(16)]
    if any(all(vals[x]==vals[x^(1<<j)] for x in range(1<<k)) for j in range(k)):return
    return bytes(48+vals[sum(((x>>a)&1)<<j for j,a in enumerate(cols))] for x in range(256))
def cases(seed,kinds,n,avoid):
    r=random.Random(seed);ans=[]
    for kind in kinds:
        while True:
            x=problem(r,kind)
            if x is not None and x not in avoid:break
        avoid.add(x);ans.append((kind,x))
    return ans
def tape(r,size):return bytes(r.randrange(1,256) for _ in range(size))
def propose(m,r):
    # All operations are edits to the transmitted program, not the readouts.
    options=[m]
    for op in range(7):
        h=bytearray(m);i=r.randrange(len(h));j=r.randrange(len(h))
        if op==0:h[i]^=1<<r.randrange(8)
        if op==1 and len(h)>1:del h[i]
        if op==2 and len(h)<16:h.insert(i,r.randrange(1,256))
        if op==3:h[i],h[j]=h[j],h[i]
        if op==4:h[i]^=h[j]
        if op==5:h[i]=r.randrange(1,256)
        if op==6:
            for _ in range(3):h[r.randrange(len(h))]^=1<<r.randrange(8)
        options.append(bytes(h))
    return options
def send(p,b):
    p.stdin.write(b+b'\n');p.stdin.flush()
    row=p.stdout.readline()
    if not row:raise RuntimeError('student stopped')
    return row.strip()
def interpret(raw):
    if raw==b'?':return None
    a,b=raw.split();mask=int(a)
    assert 0<=mask<256 and len(b)==1<<mask.bit_count() and all(48<=d<=51 for d in b)
    vals=dict(zip((i for i in range(256) if i&mask==i),b))
    return bytes(vals[i&mask] for i in range(256))
def stage(student,progs,worlds,active=False):
    # One fresh compiled Goodboy process per generation; a message restarts the experiment.
    with sp.Popen([student]+(["feedback"] if active else []),stdin=sp.PIPE,stdout=sp.PIPE) as p:
        results=[]
        for prog in progs:
            reply=send(p,prog.hex().encode())
            probes=[];s=0
            for i in range(24):probes.append(s);s^=prog[i%len(prog)]
            assert reply==(b'ready' if active else ' '.join(map(str,probes)).encode())
            assert len(probes)==24
            s=0
            for i,x in enumerate(probes):
                assert x==s
                s^=prog[i%len(prog)]
            details=[]
            for kind,g in worlds:
                if active:
                    first=list(map(int,send(p,b'?').split()));assert first==probes[:12]
                    row=bytes(g[z] for z in first)
                    second=list(map(int,send(p,row).split()))
                    shift=prog[2%len(prog)] if row[(prog[0]>>4)%12]!=row[(prog[0]&15)%12] else 0
                    assert second==[v^shift for v in probes[12:]]
                    rule=send(p,bytes(g[z] for z in second))
                else:rule=send(p,bytes(g[z] for z in probes))
                prediction=interpret(rule)
                state='pass' if prediction==g else 'none' if prediction is None else 'wrong'
                details.append((kind,state,rule.decode()))
            p.stdin.write(b'.\n')
            results.append((sum(x[1]=='pass' for x in details),sum(x[1]=='wrong' for x in details),len(set(probes)),details))
        p.stdin.close();assert p.wait()==0 and not p.stdout.read()
    return results
def costs():
    t=resource.getrusage(resource.RUSAGE_CHILDREN);return time.process_time()+t.ru_utime+t.ru_stime
def train(student,out,seed,count,generations,pilot=False):
    avoid=set();states=[];timer=costs()
    if not pilot:
        for c in range(2):
            for i in range(8):cases(59334+18031*c+i,['table']*12,12,avoid)
        cases(573074,['table']*48+['pair']*24+['mux']*24+['weight']*24+['dense']*24,144,avoid)
    before=len(avoid)
    with (out/'pedigree.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow('chain mode generation proposal program bytes distinct pass wrong chosen'.split())
        for c in range(count):
            initial=tape(random.Random(seed+51*c),12)
            course=[cases(seed+18031*c+i,['table']*12,12,avoid) for i in range(generations)]
            family={'ancestor':initial}
            for mode in ('inherit','short','reset','flat','feedback'):
                msg=initial;champ=None
                for i,problems in enumerate(course):
                    r=random.Random(seed+7919*c+i)
                    opts=propose(initial if mode=='reset' else msg,r)
                    if mode=='flat':opts=[tape(r,r.randrange(8,17)) for _ in range(8)]
                    stats=stage(student,opts,problems,mode=='feedback')
                    def score(j):
                        good,bad,unique,_=stats[j]
                        if mode=='short':return (-len(opts[j]),-j)
                        return good,-bad,-len(opts[j]),-j
                    winner=max(range(8),key=score)
                    for j,opt in enumerate(opts):
                        w.writerow([c,mode,i+1,j,opt.hex(),len(opt),stats[j][2],*stats[j][:2],int(j==winner)])
                    msg=opts[winner]
                    if mode=='flat' and (champ is None or score(winner)>champ[0]):champ=score(winner),msg
                    if mode=='inherit' and i+1 in (1,4,8):family['gen'+str(i+1)]=msg
                family[mode]=champ[1] if mode=='flat' else msg
            family['feedback_off']=family['feedback']
            family['feedback_start']=initial
            states.append(family)
    (out/'snapshots.json').write_text(json.dumps([{k:s.hex() for k,s in x.items()}for x in states],indent=1)+'\n')
    (out/'training.log').write_text(f'cpu_seconds {costs()-timer:.4f} unique_worlds {len(avoid)-before}\n')
    return states,avoid
def test(student,out,seed,states,avoid):
    tests=cases(seed,['table']*48+['pair']*24+['mux']*24+['weight']*24+['dense']*24,144,avoid)
    (out/'held.txt').write_bytes(b''.join(k.encode()+b' '+v+b'\n' for k,v in tests))
    counter=[]
    with (out/'detail.csv').open('w') as f,(out/'scores.csv').open('w') as g:
        detail=csv.writer(f,lineterminator='\n');detail.writerow('chain mode task kind status guessed'.split())
        w=csv.writer(g,lineterminator='\n');w.writerow('chain mode kind program bytes unique pass wrong none'.split())
        for c,x in enumerate(states):
            items=dict(x);m=x['inherit'];scrambled=list(m);random.Random(4873+c).shuffle(scrambled)
            items['shuffle']=bytes(scrambled)
            if len(m)>1:
                for j in range(len(m)):items[f'delete-{j}']=m[:j]+m[j+1:]
            outcomes=stage(student,list(items.values()),tests)
            for name in ('feedback','feedback_start'):
                outcomes[list(items).index(name)]=stage(student,[items[name]],tests,True)[0]
            for (label,prog),(wins,bad,unique,results) in zip(items.items(),outcomes):
                for j,(kind,status,guess) in enumerate(results):
                    detail.writerow([c,label,j,kind,status,guess])
                for k in ('all','table','pair','mux','weight','dense'):
                    subset=[status for kind,status,guess in results if kind==k or k=='all']
                    rec=[c,label,k,prog.hex(),len(prog),unique,subset.count('pass'),subset.count('wrong'),subset.count('none')]
                    w.writerow(rec);counter.append(rec)
    for label in ('ancestor','gen1','gen4','gen8','inherit','short','reset','flat','shuffle','feedback_start','feedback','feedback_off'):
        rows=[r for r in counter if r[1]==label]
        print(label,[(k,sum(r[6] for r in rows if r[2]==k))for k in ('all','table','pair','mux','weight','dense')],flush=True)
if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir();student=Path(sys.argv[2]).resolve();pilot=len(sys.argv)>3
    states,avoid=train(student,out,59334 if pilot else 630810,2 if pilot else 6,8 if pilot else 16,pilot)
    test(student,out,573074 if pilot else 845351,states,avoid)
