"""Post-hoc critique on the 100 old tasks only. No held-out data."""
import sys
import subprocess
from pathlib import Path
from collections import Counter


def add_obligation(line):
    n,m,*v=map(int,line.split())
    assert n < 64
    # State n was not present. No old transition can get there.
    transitions = sum((v[j*n:j*n+n]+[n] for j in range(m)), [])
    goals = [n+1 if g==n else g for g in v[-n:]] + [n]
    return ' '.join(map(str, [n+1, m]+transitions+goals))


def key(line):
    n,m,*v=map(int,line.split())
    c=Counter(t for t in v[-n:] if t!=n)
    k,q,h=sum(c.values()),len(c),max(c.values(), default=0)
    return n,m,k,q,h,q*h-k


def main(root, exe):
    sys.path.insert(0,str(root/'tests/invariant43'))
    from proof import prove,accepts
    lines = (root/'tests/experience43/course.txt').read_text().splitlines()
    assert len(lines)==100

    def run(data, *args):
        return subprocess.check_output([exe,*map(str,args)],
                input='\n'.join(data)+'\n',text=True,timeout=90).splitlines()

    def trials(data, rule, cap=2_000_000):
        results=run(data,*rule,cap)
        assert len(data)==len(results)
        parsed=[]
        for line, record in zip(data,results):
            words=record.split()
            if len(rule)==1:
                words.insert(0,str(rule[0]))
            policy,word,reads,tries,calls,trace=words
            assert 0<=int(reads)<=cap
            assert word=='?' or accepts(line,word)
            parsed.append((int(policy),word,int(reads),int(tries),int(calls),trace))
        return parsed

    learned=run(lines,'learn')
    rules={int(p[1]):list(map(int,p[2:6])) for p in map(str.split,learned) if p[0]=='gate'}
    print('rules',rules)
    assert rules[4]==[134,12,449,411]
    changed=run(lines,'edit',64)
    padded=list(map(add_obligation,lines))
    original={k:trials(lines,r) for k,r in rules.items()}
    assert original[0]==original[1]
    for name,data in (('edit64',changed),('inert',padded)):
        proofwork=[prove(a,b) for a,b in zip(lines,data)]
        assert all(p=='=' for p,c in proofwork)
        print(name,'proved',len(proofwork),'max_states',max(c for p,c in proofwork))
        res={k:trials(data,r) for k,r in rules.items()}
        for k in rules:
            pairs=list(zip(original[k],res[k]))
            assert all(x[1]==y[1] for x,y in pairs)
            print(name,'gate',k,'branch_flips',sum(x[0]!=y[0] for x,y in pairs),
                  'trace_changes',sum(x[5]!=y[5] for x,y in pairs),
                  'old_reads',sum(x[2] for x,y in pairs),
                  'new_reads',sum(y[2] for x,y in pairs))
        if name=='edit64':
            pairs=[(j,x,y) for j,(x,y) in enumerate(zip(res[0],res[1]),1) if x!=y]
            print('different outputs gate 0 vs 1',len(pairs),'gate 1 cheaper',
                  sum(y[2]<x[2] for j,x,y in pairs))
            for j,x,y in pairs:
                print('row',j,'gate0',x,'gate1',y)
        else:
            # For removed or added work, charge both paths on the very same
            # padded inputs. Change only the branch selector.
            A=trials(data,[449])
            B=trials(data,[411])
            keep=[a if x[0]==449 else b for x,a,b in zip(original[4],A,B)]
            diff=[(i+1,x,y,z) for i,(x,y,z) in enumerate(zip(original[4],res[4],keep)) if y[0]!=z[0]]
            print('inert gate 4, switching costs more/equal/less',
                  [sum((y[2]>z[2])-(y[2]<z[2])==d for j,x,y,z in diff) for d in (1,0,-1)])
            print('same padded tasks: keep old choices',sum(z[2] for z in keep),
                  'actual',sum(r[2] for r in res[4]))
            for j,x,y,z in diff:
                print('inert row',j,'original',x,'actual',y,'keep',z)
    print('row 31, n m k q h q*h-k',key(lines[30]),'->',key(padded[30]))
    print('all-word verdict, state count',prove(lines[30],padded[30]))
    for cap in (16_384,50_000):
        for rule in [rules[4],[449],[411]]:
            print('cap',cap,'program',rule,'before, after',
                  *trials([lines[30],padded[30]],rule,cap))


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3:
        raise SystemExit('python3 -B review.py ROOT MODEL')
    main(*[Path(s).resolve() for s in sys.argv[1:]])
