"""Evaluate frozen channels. The receivers get only public observations via stdin."""
from measure import *
from reserve import load
import shutil
def build_last(d,lib):
    seen={bytes(g) for _,_,_,g in original(lib,d/'arena')}
    for i in range(1,5):
        seen.update(bytes(g) for _,_,_,g in exam(lib,d/f'bank{i}.csv'))
    lines=(d/'arena/dev.txt').read_text().splitlines()
    dev=[]
    for k in range(0,len(lines),128):
        rows=[tuple(map(int,s.split())) for s in lines[k:k+128]]
        dev.append([((x+28)*57+y+28,z) for x,y,z in rows if max(abs(x),abs(y))<=28])
    mod=load(E/'authors/L/bank.py','L')
    with (d/'bank5.csv').open('x') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(('group','id','category','expression','sample_seed','sha256'))
        n=0
        for split,seed in enumerate((5886064,8036121),1):
            count=0
            for name,s in mod.problems(split,seed):
                if len(s)>75:continue
                g=grid(lib,s)
                if bytes(g) in seen or min(g)==max(g) or max(g)>=10**9 or min(g)<=-10**9:continue
                if any(all(g[i]==v for i,v in z) for z in dev):continue
                seen.add(bytes(g));n+=1;count+=1
                w.writerow((f'L{split}',100+n,name,s,9401187+32957*5+n,hashlib.sha256(bytes(g)).hexdigest()))
                if count==60:break
            print('novel tasks',split,count,flush=True)
            assert count>0
def init(d):
    s=d/'signal'
    lib=oracle(d)
    (d/'bank1.in').write_text(''.join(x[2] for x in exam(lib,d/'bank1.csv')))
    sp.run(['sh',T/'channel.sh',s],cwd=R,check=True)
    assert signature(s/'choices.txt')==signature(E/'signal/choices.txt')
    assert signature(s/'start.db')==signature(d/'native/memory/rank-100.db')
    sp.run(['cc','-std=c11','-O3','-I',s,'-DSTRATEGY="strong.h"',T/'driver.c','-lm','-o',s/'strong'],check=True)
    for k in 'jk':
        sp.run(['cc','-std=c11','-O3','-I',s,E/f'messages/{k}/receive.c','-lm','-o',s/k],check=True)
    if not (d/'bank5.csv').exists():build_last(d,lib)
    return lib,s
def execute(lib,s,cmd,rows):
    text=''.join(x[2] for x in rows)
    t=cpu()
    p=sp.run(cmd,cwd=s,env=ENV,input=text,capture_output=True,text=True,check=True)
    ms=round((cpu()-t)*1000,3)
    out=[]
    for line,(_,i,_,g) in zip(p.stdout.splitlines(),rows):
        term,attempts=line.split()[:2]
        status,bad=check(lib,term,g)
        assert status!='invalid' and 0<=int(attempts)<=16000
        out.append((i,status,term,int(attempts),bad))
    assert len(out)==len(p.stdout.splitlines())==len(rows)
    return out,p.stderr,ms
def run_last(d):
    lib,s=init(d)
    cases=exam(lib,d/'bank5.csv')
    out=d/'channel-eval';out.mkdir()
    arms={'strong':['./strong','start.db']}
    for k in 'jk':
        for c in ('empty','random','shuffle','bytes'):
            arms[k+'-'+c]=['./'+k,E/f'messages/{k}/{c}.bin']
    for c in ('empty','random','shuffle','direct','language'):
        arms['s-'+c]=['./rx',E/f'signal/{c}.bin']
    def save(name,header):
        f=(out/name).open('w');w=csv.writer(f,lineterminator='\n');w.writerow(header.split());return w
    scores=save('scores.csv','split arm pass wrong none attempts cold_ms cpu1 cpu2 cpu3 gained lost gain_vs_empty loss_vs_empty')
    detail=save('detail.csv','split arm id status expression attempts counterexample')
    flips=save('flip.csv','arm bit gene pass wrong none tries gained_ids lost_ids changed')
    allres={}
    for split in ('L1','L2'):
        rows=[r for r in cases if r[0]==split]
        vals={};times={k:[]for k in arms}
        for r in range(3):
            keys=list(arms);random.Random(30628+r).shuffle(keys)
            for k in keys:
                v,log,t=execute(lib,s,arms[k],rows[::-1] if r==1 else rows)
                times[k].append(t)
                if not r:
                    vals[k]=v
                    (out/(split+'-'+k+'.trace')).write_text(log)
                    detail.writerows((split,k,*z) for z in v)
                else:assert vals[k]==(v[::-1] if r==1 else v)
        assert vals['s-empty']==vals['strong']
        for k,v in vals.items():
            allres.setdefault(k,[]).extend(v)
            at=Counter(z[1] for z in v)
            def diff(base):
                return [sum((a[1]=='pass')-(b[1]=='pass')==sign for a,b in zip(v,vals[base])) for sign in (1,-1)]
            baseline=k[0]+'-empty' if '-' in k else k
            result=[split,k,at['pass'],at['wrong'],at['none'],sum(z[3] for z in v),statistics.median(times[k]),*times[k],*diff('strong'),*diff(baseline)]
            scores.writerow(result);print(*result,flush=True)
    for arm in ('direct','language'):
        raw=int.from_bytes((E/f'signal/{arm}.bin').read_bytes(),'little')
        ref=allres['s-'+arm]
        for i in range(32):
            (s/'alter.bin').write_bytes((raw^(1<<i)).to_bytes(4,'little'))
            v,log,t=execute(lib,s,['./rx','alter.bin'],cases)
            at=Counter(z[1] for z in v)
            ids=[' '.join(str(a[0]) for a,b in zip(v,ref) if (a[1]=='pass')-(b[1]=='pass')==sign) for sign in (1,-1)]
            flips.writerow([arm,i+1,log.strip(),at['pass'],at['wrong'],at['none'],sum(z[3] for z in v),*ids,sum(a!=b for a,b in zip(v,ref))])
if __name__=='__main__':run_last(Path(sys.argv[1]).resolve())
