"""Post-hoc removal and CPU controls. Exclude all first-round cases from the extension."""
from channel_eval import *
from shrink import shrink
from statistics import median
def more(d,lib):
    seen={bytes(g) for _,_,_,g in original(lib,d/'arena')}
    for i in range(1,6):seen.update(bytes(g) for _,_,_,g in exam(lib,d/f'bank{i}.csv'))
    lines=(d/'arena/dev.txt').read_text().splitlines()
    dev=[]
    for k in range(0,len(lines),128):
        rows=[tuple(map(int,s.split())) for s in lines[k:k+128]]
        dev.append([((x+28)*57+y+28,z) for x,y,z in rows if max(abs(x),abs(y))<=28])
    mod=load(E/'authors/L/bank.py','extra')
    with (d/'bank6.csv').open('x') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(('group','id','category','expression','sample_seed','sha256'))
        n=0
        for split,seed in enumerate((5886064,8036121),1):
            for name,s in mod.problems(split,seed):
                if len(s)>75:continue
                g=grid(lib,s)
                if bytes(g) in seen or min(g)==max(g) or max(g)>=10**9 or min(g)<=-10**9:continue
                if any(all(g[i]==v for i,v in z) for z in dev):continue
                seen.add(bytes(g));n+=1
                w.writerow((f'L{split}',100+n,name,s,9401187+32957*6+n,hashlib.sha256(bytes(g)).hexdigest()))
def inspect(d):
    s=d/'signal';out=d/'followup';out.mkdir()
    if not (s/'cost').is_file():shrink(d)
    small=(d/'shrink/small.bin').read_bytes()
    assert small==(E/'shrink/small.bin').read_bytes()
    lab=E/'messages/k';lib=oracle(d)
    more(d,lib)
    def write(name,cols):
        f=(out/name).open('w')
        w=csv.writer(f,lineterminator='\n');w.writerow(cols.split());return w
    def measure(cmd,rows):
        before=cpu()
        p=sp.run(cmd,capture_output=True,input=''.join(r[2] for r in rows),text=True,cwd=s,env=ENV,check=True)
        elapsed=round((cpu()-before)*1000,3)
        setup=int(next(v.split()[1] for v in p.stderr.splitlines() if v.startswith('setup ')))
        assert len(p.stdout.splitlines())==len(rows)
        result=[]
        for row,(_,i,_,truth) in zip(p.stdout.splitlines(),rows):
            term,attempts,stamp=row.split();state,bad=check(lib,term,truth)
            assert state!='invalid' and int(attempts)<=int(cmd[2])
            result.append((i,state,term,int(attempts),bad,int(stamp)))
        return result,setup,elapsed,p.stderr
    def diff(v,base):
        return [' '.join(str(a[0]) for a,b in zip(v,base) if (a[1]=='pass')-(b[1]=='pass')==sign) for sign in [1,-1]]
    def summary(v):
        c=Counter(a[1] for a in v)
        return [c['pass'],c['wrong'],c['none'],sum(a[3] for a in v)]
    cost=write('timing.csv','bank arm repeat setup_us cpu_ms pass wrong none attempts pass50 pass75 pass100')
    compare=write('scores.csv','bank arm pass wrong none attempts cpu_ms setup_us pass50 pass75 pass100 gained_vs_empty lost_vs_empty')
    detail=write('detail.csv','bank arm id status term attempts counterexample')
    experiment=write('perturb.csv','bank arm number plans pass wrong none attempts gained lost')
    commands={'strong':['./cost','strong','16000','start.db'],'empty':['./cost','full','16000',lab/'empty.bin'],
              'full':['./cost','full','16000',lab/'bytes.bin'],'small':['./cost','compact','16000',d/'shrink/small.bin']}
    for method in ('strong','empty'):
        for k in ('32000','48000'):
            commands[method+k]=commands[method].copy();commands[method+k][2]=k
    raw=(lab/'bytes.bin').read_bytes()
    original_data=list(csv.DictReader((d/'channel-eval/detail.csv').open()))
    for bank in (5,6):
        rows=exam(lib,d/f'bank{bank}.csv')
        times={a:[] for a in commands};sol={}
        for repeat in range(3):
            order=list(commands);random.Random(7175+repeat).shuffle(order)
            for arm in order:
                v,t,cpu_ms,log=measure(commands[arm],rows)
                stat=[sum(r[1]=='pass' and r[-1]<=ms*1000 for r in v) for ms in (50,75,100)]
                cost.writerow([bank,arm,repeat,t,cpu_ms,*summary(v),*stat])
                times[arm].append((cpu_ms,t,*stat))
                res=[r[:-1] for r in v]
                if repeat:assert res==sol[arm]
                else:
                    sol[arm]=res
                    detail.writerows((bank,arm,*x) for x in res)
                    if arm in ('full','small'):(out/f'{bank}-{arm}.trace').write_text(log)
                    if bank==5 and arm in ('strong','empty','full'):
                        label={'strong':'strong','empty':'k-empty','full':'k-bytes'}[arm]
                        assert [(int(z['id']),z['status'],z['expression'],int(z['attempts']),z['counterexample']) for z in original_data if z['arm']==label]==res
        for arm,v in sol.items():
            res=[bank,arm,*summary(v),*map(median,zip(*times[arm])),*diff(v,sol['empty'])]
            compare.writerow(res);print(*res,flush=True)
        def disturb(label,num,cmd,data,base):
            (s/'changed.bin').write_bytes(data)
            v,_,_,log=measure(['./cost',cmd,'16000','changed.bin'],rows)
            experiment.writerow([bank,label,num,log.count('plan '),*summary(v),*diff(v,sol[base])])
        if bank==5:
            for i in range(len(raw)//96):disturb('withdraw',i+1,'full',raw[:96*i]+raw[96*(i+1):],'full')
            sample=next(r for r in rows if r[1]==132)
            signal=write('signal-132.csv','bit gene status term attempts')
            actual=int.from_bytes((E/'signal/direct.bin').read_bytes(),'little')
            for i in range(33):
                (s/'bit.bin').write_bytes((actual^(0 if i==0 else 1<<(i-1))).to_bytes(4,'little'))
                v,log,_=execute(lib,s,['./rx','bit.bin'],[sample])
                signal.writerow([i,log.strip(),*v[0][1:4]])
        else:
            ix=[];i=0
            while i<len(small):
                n=small[i];i+=1
                for j in range(n):ix.append(i);i+=3
            assert i==len(small)
            for seed in range(80364,80376):
                rng=random.Random(seed)
                data=bytearray(small);values=[data[j+2] for j in ix];rng.shuffle(values)
                for j,z in zip(ix,values):data[j+2]=z
                disturb('shuffle',seed,'compact',data,'empty')
                for j in ix:
                    for k,b in enumerate((4,4,16)):data[j+k]=rng.randint(-b,b)&255
                disturb('random',seed,'compact',data,'empty')
        # Check the actual Goodboy products of all successes attributable to the message.
        coords=''.join(f'{i//57-28}\n{i%57-28}\n' for i in range(3249))
        seen=set()
        for arm in ('full','small'):
            for item,prior,row in zip(sol[arm],sol['empty'],rows):
                i,status,term,_,_=item
                if status!='pass' or prior[1]=='pass' or term in seen:continue
                seen.add(term);path=out/f'answer-{bank}-{i}-{arm}.boy'
                source=sp.check_output([R/'build/goodboy','emit','--render-grid','28',term],env=ENV)
                path.write_bytes(source)
                sp.run([R/'build/goodboy','build',s/'verify',path],env=ENV,check=True)
                answer=sp.check_output([s/'verify'],env=ENV,input=coords,text=True)
                assert list(map(int,answer.splitlines()))==list(row[3])
if __name__=='__main__':inspect(Path(sys.argv[1]).resolve())
