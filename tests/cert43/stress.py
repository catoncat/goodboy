"""Pre-holdout stress test, including rules simpler than those used in training."""
from pilot import *
from design import design
def stress(d,student):
    assert design().hex() in (Path(__file__).parent/'question.boy').read_text()
    base=archive()
    cases=[('all'+str(m.bit_count()),bytes(int((x&m)==m) for x in range(256))) for m in range(1,256) if m.bit_count()<=4]
    cases.extend((k,t) for k,t in base)
    with sp.Popen([student],stdin=sp.PIPE,stdout=sp.PIPE) as p,d.open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow('method family cases unique ambiguous violated outside'.split())
        for m in '34567':
            r={}
            for k,t in cases:
                obs,row=interact(p,t,m);c=validate(obs,t,row)
                r.setdefault(k,[]).append(c)
            for k,stats in r.items():
                w.writerow([m,k,len(stats)]+[stats.count(c) for c in ('unique','ambiguous','violated','outside')])
            print(m,{k:sum(v=='unique' for v in ns)for k,ns in r.items()},flush=True)
        p.stdin.close();assert p.wait()==0
if __name__=='__main__':stress(Path(sys.argv[1]),sys.argv[2])
