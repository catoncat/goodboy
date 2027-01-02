"""Paired replay, including the attempts saved by each deletion. No model or hints."""
from native import *
def audit(d):
    lib=oracle(d)
    n=d/'native';mem=n/'memory';out=d/'audit';out.mkdir()
    suites={i:exam(lib,d/f'bank{i}.csv') for i in (2,3,4)}
    def csvout(name,cols):
        f=(out/name).open('w')
        w=csv.writer(f,lineterminator='\n');w.writerow(cols.split());return w
    costs=csvout('budgets.csv','bank arm cap pass wrong none attempts ms area_pass')
    for bank,rows in suites.items():
        book=list(csv.DictReader((n/str(bank)/'detail.csv').open()))
        for mode in ('empty','merge-100','rank-100','active','random'):
            vals=[r for r in book if r['snapshot']==mode]
            for cap in (4000,8000,12000,16000):
                cmd=[GB,'infer','-' if mode=='empty' else mem/(mode+'.db')]
                t=cpu()
                raw=sp.check_output(cmd,env=dict(ENV,GOODBOY_BUDGET=str(cap)),text=True,input=''.join(a[2] for a in rows))
                ms=round((cpu()-t)*1000,3)
                cnt=Counter();area=tr=0
                assert len(vals)==len(rows)==len(raw.splitlines())
                for (_,idx,q,g),r,line in zip(rows,vals,raw.splitlines()):
                    term,attempts,*_=line.split();attempts=int(attempts)
                    assert attempts==min(cap,int(r['tries'])) and term==(r['expression'] if int(r['tries'])<=cap else '?'),(cap,bank,mode,line,r)
                    status,_=check(lib,term,g);cnt[status]+=1;tr+=attempts
                    if status=='pass':area+=cap+1-max(4,attempts)
                costs.writerow([bank,mode,cap,cnt['pass'],cnt['wrong'],cnt['none'],tr,ms,area])
    proof=csvout('verified-actions.csv','source reuse reject total')
    for name in ('merge-10.log','merge-50.log','merge-100.log','random.csv','active.csv'):
        c=Counter()
        for r in csv.DictReader((mem/name).open()):
            u=grid(lib,r['action']);v=grid(lib,r['earlier'])
            if r['decision']=='reuse':assert bytes(u)==bytes(v)
            else:
                p=int(r['witness']) if 'witness' in r else (int(r['witness_x'])+28)*57+int(r['witness_y'])+28
                assert 0<=p<3249 and u[p]!=v[p]
            c[r['decision']]+=1
        proof.writerow((name,c['reuse'],c['reject'],sum(c.values())))
    wrong=csvout('ambiguity.csv','bank mode id candidate different inner_different first_error')
    for bank,rows in suites.items():
        truth={i:g for _,i,_,g in rows}
        for r in csv.DictReader((n/str(bank)/'detail.csv').open()):
            if r['status']!='wrong' or r['snapshot'] not in ('empty','rank-100','active'):continue
            g=truth[int(r['id'])];v=grid(lib,r['expression'])
            bad=[i for i in range(3249) if v[i]!=g[i]]
            inner=sum(max(abs(i//57-28),abs(i%57-28))<=12 for i in bad)
            assert bool(int(r['inner_identical']))==(not inner)
            wrong.writerow([bank,r['snapshot'],r['id'],r['expression'],len(bad),inner,r['counterexample']])
    base=(mem/'rank-100.db').read_bytes()
    path=out/'intervention.db'
    def solve(db,rows):
        path.write_bytes(db)
        text,ms=call('infer',path,stdin=''.join(x[2] for x in rows))
        answers=[]
        for line,(_,i,_,g) in zip(text.splitlines(),rows):
            term,nt,*_=line.split()
            answers.append((check(lib,term,g)[0],term,int(nt)))
        assert len(answers)==len(rows)
        return answers,ms
    controls=csvout('controls.csv','bank intervention pass wrong none attempts ms gained_vs_rank lost_vs_rank first_attempts')
    refs={}
    def trial(label,db):
        for bank,rows in suites.items():
            vals,ms=solve(db,rows);ref=refs.setdefault(bank,vals);cnt=Counter(r[0] for r in vals)
            diff=[' '.join(str(q[1]) for q,a,b in zip(rows,vals,ref) if (a[0]=='pass')-(b[0]=='pass')==s) for s in (1,-1)]
            controls.writerow([bank,label,cnt['pass'],cnt['wrong'],cnt['none'],sum(v[2] for v in vals),ms,*diff,vals[0][2]])
    trial('rank',base)
    for k,b in enumerate(base):
        if b:trial('delete-'+str(k),base[:k]+bytes([0])+base[k+1:])
    for seed in range(12):
        p=list(base);random.Random(52451+seed).shuffle(p);trial('permute-'+str(seed),bytes(p))
    for seed in range(3):
        rng=random.Random(85392+seed)
        def word(k):
            if not k:return rng.choice('xy01')
            op=rng.choice('+-*mna')
            if op=='a':return op+word(k-1)
            h=rng.randrange(k);return op+word(h)+word(k-1-h)
        train=[]
        for i in range(100):
            w=word(2+i%2);g=grid(lib,w)
            train.append(samples(lib,g,71831+i)+''.join(f'{k//57-28} {k%57-28} {z}\n' for k,z in enumerate(g)))
        p=out/f'unrelated-{seed}.db'
        log,ms=call('study','rank','-',p,'3261',stdin=''.join(train))
        (out/f'unrelated-{seed}.log').write_text(f'process_ms {ms}\n'+log)
        trial(f'unrelated-{seed}',p.read_bytes())
    active=(mem/'active.db').read_bytes()
    assert active[:42]==base and active[42:46]==b'\nEQ2'
    erased=active[:46]+bytes(455)+active[501:]
    for bank,rows in suites.items():assert solve(erased,rows)[0]==refs[bank]
    trail=csvout('withdraw.csv','bank id removed last_removed earlier status expression attempts')
    actions=[r for r in csv.DictReader((mem/'active.csv').open()) if r['decision']=='reuse']
    # First benefit on author I, descriptive post-hoc boundary test.
    target=[x for x in suites[4] if x[1]==120]
    v=bytearray(active)
    for k in range(len(actions)+1):
        if k:
            r=actions[k-1];idx=46+int(r['slot']);bit=1<<int(r['code'])
            assert v[idx]&bit
            v[idx]^=bit
        if k in (0,1,236,237,238,239,len(actions)):
            answer=solve(v,target)[0][0]
            trail.writerow([4,120,k,r['action'] if k else '',r['earlier'] if k else '',*answer])
    assert bytes(v)==erased
    path.unlink()
if __name__=='__main__':audit(Path(sys.argv[1]).resolve())
