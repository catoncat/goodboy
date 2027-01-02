"""Compare the frozen learners. The author and solver have separate processes."""
from pilot import *
from collections import Counter
import runpy,tempfile
T=Path(__file__).resolve().parent
D=E/'cert43'
def prior():
    sys.path.insert(0,str(T.parent/'culture43'))
    from behavior import exclude,cases
    used,kinds=exclude()
    for c in range(6):
        for i in range(17):cases(821553+c*10831+i,['table']*8,8,used)
    cases(5071826,kinds,144,used)
    ret={bytes(x-48 for x in g) for g in used}
    ret.update(bytes(int((x&m)==m) for x in range(256)) for m in range(1,256) if m.bit_count()<=4)
    return ret
def foreign(p,t):
    p.stdin.write(b'?\n');p.stdin.flush()
    obs=[]
    while True:
        raw=p.stdout.readline().strip()
        if raw==b'.':return obs,None
        x=int(raw)
        assert 0<=x<256 and x not in dict(obs) and len(obs)<24
        obs.append((x,t[x]))
        p.stdin.write(bytes([48+t[x],10]));p.stdin.flush()
def childtime():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_stime+r.ru_utime
def runprog(cmd,ts,settings=None):
    results=[]
    with tempfile.TemporaryDirectory() as cwd:
        b=childtime();start=time.monotonic()
        with sp.Popen(cmd,cwd=cwd,stdin=sp.PIPE,stdout=sp.PIPE,env={'PATH':'/usr/bin:/bin'}) as p:
            for i,(k,t) in enumerate(ts):
                results.append(foreign(p,t) if settings is None else interact(p,t,settings[i]))
            p.stdin.close();assert p.wait()==0 and not p.stdout.read()
        return results,round((childtime()-b)*1e3,3),round((time.monotonic()-start)*1e3,3)
def truthset():
    ts=runpy.run_path(str(D/'AC/author.py'))['tasks']()
    assert len(ts)==144==len(set(t for k,t in ts))
    assert sorted(Counter(k for k,t in ts).values())==[48]*3
    assert all(isinstance(t,bytes) and len(t)==256 and max(t)<=3 and 1<=len(needs(t))<=4 for k,t in ts)
    return ts
def resolve(d,student):
    d.mkdir();ts=truthset();seen=prior()
    (d/'exam.txt').write_text(''.join(k+' '+t.hex()+'\n' for k,t in ts))
    arms={'fixed':'0'+fixed().hex(),'fill':'0','disagree':'1','weighted':'3','extend':'4','early':'6','combined':'7','mismatch':None,'AA':None,'AB':None}
    paired=None;primary=None
    with (d/'scores.csv').open('w') as f,(d/'routes.csv').open('w') as g,(d/'cost.csv').open('w') as h:
        w=csv.writer(f,lineterminator='\n');w.writerow('method group n unique ambiguous queries'.split())
        r=csv.writer(g,lineterminator='\n');r.writerow('method task family fresh switches status points readings rule'.split())
        clk=csv.writer(h,lineterminator='\n');clk.writerow('method cpu_ms wall_ms'.split())
        for a,s in arms.items():
            if s is not None:raw,cpu,wall=runprog([student],ts,[s]*len(ts))
            elif a=='mismatch':raw,cpu,wall=runprog([student],ts,paired[1:]+paired[:1])
            else:
                cmd=[sys.executable,'-IBS',T/'worker.py',D/a/'policy.py']
                raw,cpu,wall=runprog(cmd,ts)
                rev,_,_=runprog(cmd,ts[::-1]);assert raw==rev[::-1]
            clk.writerow((a,cpu,wall))
            if a=='combined':
                paired=['0'+bytes(x for x,y in obs).hex() for obs,_ in raw];primary=raw
            groups={}
            for i,((k,t),(obs,out)) in enumerate(zip(ts,raw)):
                cert=validate(obs,t,out) if out is not None else check(t,obs)
                assert cert in ('unique','ambiguous')
                if cert=='ambiguous':
                    u,v=witness(obs)
                    assert max(len(needs(u)),len(needs(v)))<=4
                for label in ('all',k,'bits'+str(len(needs(t))),'repeated' if t in seen else 'fresh'):
                    groups.setdefault(label,[]).append((cert,len(obs)))
                r.writerow([a,i,k,int(t not in seen),len(needs(t)),cert,bytes(x for x,y in obs).hex(),''.join(str(y) for x,y in obs),out.decode() if out else ''])
                if a=='mismatch' and cert=='ambiguous' and t not in seen and not (d/'example.json').exists():
                    chosen,rule=primary[i]
                    if check(t,chosen)=='unique' and check(t,chosen[:-1])=='ambiguous':
                        u,v=witness(chosen[:-1]);rival=u if u!=t else v
                        x,y=chosen[-1];assert rival[x]!=y
                        (d/'example.json').write_text(json.dumps(dict(task=i,observations=chosen,rule=rule.decode(),truth=t.hex(),
                            rival=rival.hex(),support=[needs(t),needs(rival)],last=[x,y,rival[x]],mismatch=obs),indent=1)+'\n')
            for label,rs in groups.items():
                ok=sum(c=='unique' for c,q in rs);w.writerow([a,label,len(rs),ok,len(rs)-ok,sum(q for c,q in rs)])
                if label=='all':print(a,len(rs),ok,cpu,flush=True)
if __name__=='__main__':resolve(Path(sys.argv[1]),Path(sys.argv[2]).resolve())
