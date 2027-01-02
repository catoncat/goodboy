"""Fresh author after all message and strategy development. No feedback to a searcher."""
from followup import *
def bank(d,lib):
    seen={bytes(g) for _,_,_,g in original(lib,d/'arena')}
    for i in range(1,7):seen.update(bytes(g) for _,_,_,g in exam(lib,d/f'bank{i}.csv'))
    lines=(d/'arena/dev.txt').read_text().splitlines()
    dev=[]
    for k in range(0,len(lines),128):
        rows=[tuple(map(int,s.split())) for s in lines[k:k+128]]
        dev.append([((x+28)*57+y+28,z) for x,y,z in rows if max(abs(x),abs(y))<=28])
    mod=load(E/'authors/O/bank.py','O')
    with (d/'bank7.csv').open('x') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(('group','id','category','expression','sample_seed','sha256'))
        n=0
        for split,seed in enumerate((973108,8260356),1):
            count=0
            for name,s in mod.problems(split,seed):
                if len(s)>75:continue
                g=grid(lib,s)
                if bytes(g) in seen or min(g)==max(g) or max(g)>=10**9 or min(g)<=-10**9:continue
                if any(all(g[i]==v for i,v in z) for z in dev):continue
                seen.add(bytes(g));n+=1;count+=1
                w.writerow((f'O{split}',100+n,name,s,9401187+32957*7+n,hashlib.sha256(bytes(g)).hexdigest()))
                if count==60:break
            print('available',split,count,flush=True)
def replicate(d):
    lib=oracle(d);s=d/'signal'
    bank(d,lib)
    data=exam(lib,d/'bank7.csv')
    out=d/'replication';out.mkdir()
    arms={'empty':[R/'build/goodboy-cards','--empty'],'small':[R/'build/goodboy-cards'],
          'full':['./k',E/'messages/k/bytes.bin'],'strong':['./strong','start.db'],
          'cold':[R/'build/goodboy','infer','-']}
    for key in ('rank-10','rank-50','rank-100','merge-100','active','random'):
        arms[key]=[R/'build/goodboy','infer',d/'native/memory'/(key+'.db')]
    for mode in ('direct','language','random','shuffle'):
        arms['signal-'+mode]=['./rx',E/f'signal/{mode}.bin']
    def write(name,cols):
        f=(out/name).open('w')
        w=csv.writer(f,lineterminator='\n');w.writerow(cols.split());return w
    scores=write('scores.csv','group arm pass wrong none attempts cpu_ms base gained lost first first_tries')
    details=write('detail.csv','group arm id status term attempts counterexample')
    def record(label,vs,ref,base,ms):
        for group in ('O1','O2','all'):
            ids=[i for i,r in enumerate(data) if r[0]==group or group=='all']
            a=[vs[i] for i in ids];c=Counter(q[1] for q in a)
            diff=[' '.join(str(vs[i][0]) for i in ids if (vs[i][1]=='pass')-(ref[i][1]=='pass')==sign) for sign in [1,-1]]
            row=[group,label,c['pass'],c['wrong'],c['none'],sum(q[3] for q in a),ms if group=='all' else '',base,*diff,a[0][1],a[0][3]]
            scores.writerow(row)
            if group=='all':print(*row,flush=True)
    solution={};tt={k:[] for k in arms}
    for j in range(3):
        order=list(arms);random.Random(8904+j).shuffle(order)
        for k in order:
            v,log,t=execute(lib,s,arms[k],data[::-1] if j==1 else data)
            tt[k].append(t)
            if j==0:
                solution[k]=v
                details.writerows((r[0],k,*a) for r,a in zip(data,v))
                if k in ('small','full'):(out/(k+'.trace')).write_text(log)
            else:assert solution[k]==(v[::-1] if j==1 else v)
    assert solution['strong']==solution['rank-100']
    assert solution['small']==execute(lib,s,['./cost','compact','16000',d/'shrink/small.bin'],data)[0]
    for k,v in solution.items():
        base='empty' if k in ('empty','small','full') else 'strong' if k.startswith('signal-') or k in ('active','random') else 'cold'
        record(k,v,solution[base],base,median(tt[k]))
    raw=(d/'shrink/small.bin').read_bytes();ix=[];i=0
    while i<len(raw):
        n=raw[i];i+=1
        for j in range(n):ix.append(i);i+=3
    for seed in range(80364,80376):
        rng=random.Random(seed)
        buf=bytearray(raw);values=[buf[j+2] for j in ix];rng.shuffle(values)
        for j,z in zip(ix,values):buf[j+2]=z
        for mode in ('shuffle','random'):
            if mode=='random':
                for j in ix:
                    for k,b in enumerate((4,4,16)):buf[j+k]=rng.randint(-b,b)&255
            (s/'control.bin').write_bytes(buf)
            v,_,t=execute(lib,s,['./cost','compact','16000','control.bin'],data)
            record(f'{mode}-{seed}',v,solution['empty'],'empty',t)
    coords=''.join(f'{i//57-28}\n{i%57-28}\n' for i in range(3249))
    for (i,verdict,term,_,_),prev,(_,_,_,g) in zip(solution['small'],solution['empty'],data):
        if verdict!='pass' or prev[1]=='pass':continue
        path=out/f'answer-{i}.boy'
        path.write_bytes(sp.check_output([R/'build/goodboy','emit','--render-grid','28',term],env=ENV))
        sp.run([R/'build/goodboy','build',s/'new-app',path],env=ENV,check=True)
        answer=sp.check_output([s/'new-app'],env=ENV,input=coords,text=True)
        assert list(map(int,answer.splitlines()))==list(g)
if __name__=='__main__':replicate(Path(sys.argv[1]).resolve())
