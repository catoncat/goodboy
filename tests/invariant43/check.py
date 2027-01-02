"""Check edits on every 2 or 3 state world with two ordered actions.

python3 -B check.py ROOT DESIGNS

The independent reference explores whole transformations of both systems
for every common word. The checks make no depth-16 solver assumption.

Why the completed construction is sound
----------------------------------------
Every named destination initially has a distinct colour. Refinement can
only split classes, and a strict split increases their count. For n <= 64,
depth 64 lets the algorithm reach a round with no split. In that partition,
two same-coloured states have same-coloured successors under each action.
Let pi map each new state to its original and every old state to itself.
The edit sends every v under every action a to some u for which pi(u) has
the colour of a(pi(v)). Thus after any prefix, including the empty prefix,
the actual projected state and its old counterpart have the same colour.
A named destination is a singleton colour and cannot be copied. Matching
that colour is therefore exactly hitting the destination in either world.
The added starts are unconstrained. Conjunction over all old starts proves
equality of the entire accepted language, and hence of its shortlex minimum.

This argument presumes complete deterministic tables with a fixed alphabet
and fixed goals, and the actual, stable partition of the same input. It
does not imply identical trajectories, equal search cost, or equal answers
under a solver's timeout. Truncated refinement and arbitrary cell edits
below are deliberate negative controls. The finite differential check runs
one seed per world and setting, not all seeds or all larger dimensions.
"""
from collections import Counter, deque
from itertools import product
from pathlib import Path
from subprocess import run, check_output
from tempfile import TemporaryDirectory
import importlib.util
import sys

HARNESS = r'''
fn main() -> int {
    var index=1u;
    while true {
        let line=read_line();
        if eof() {break;}
        let data=exp_world(line);
        let p=partition(data,64u);
        let q=partition(data,0u);
        var fields=show(p.rounds)+" "+show(p.classes);
        each i in data.n {fields=fields+" "+show(p.colour[i]);}
        print(fields);
        print(serialize(write_variant(data,p,index,0u).world));
        print(serialize(write_variant(data,p,index+11u,64u).world));
        print(serialize(write_variant(data,q,index,0u).world));
        index=index+1u;
    }
    return 0;
}
'''


def encode(n, table, goal):
    return ' '.join(map(str, (n, 2) + tuple(table) + tuple(goal)))


def cases():
    for n in (2, 3):
        for table in product(range(n),repeat=2*n):
            for goal in product(range(n+1),repeat=n):
                yield encode(n, table, goal)


def decode(line):
    n,m,*v=map(int,line.split())
    assert 2 <= n <= 64 and m == 2 and len(v)==n*3
    assert all(0 <= x < n for x in v[:-n]) and all(0 <= x <= n for x in v[-n:])
    return n, (v[:n],v[n:2*n]), v[-n:]


def exact(x,y):
    """Close the pair of *full* simultaneous state transformations, including unused starts."""
    n,a,g=x
    k,b,h=y
    moves=[bytes(u+[n+i for i in v]).ljust(256,b'\0') for u,v in zip(a,b)]
    left=[(i,v) for i,v in enumerate(g) if v!=n]
    right=[(n+i,n+v) for i,v in enumerate(h) if v!=k]
    start=bytes(range(n+k))
    seen={start}
    queue=deque([(start,'')])
    while queue:
        state,path=queue.popleft()
        if all(state[i]==v for i,v in left) != all(state[i]==v for i,v in right):
            return path or '_', len(seen)
        for letter,op in zip('ab',moves):
            nxt=state.translate(op)
            if nxt not in seen:
                seen.add(nxt)
                queue.append((nxt,path+letter))
    return '=',len(seen)


def partition_ok(x, labels):
    """Compare every pair against direct distinguishing-word reachability."""
    n,rows,goal=x
    observed=set(goal)-{n}
    for i in range(n):
        for j in range(i):
            frontier=[(i,j)]
            seen=set(frontier)
            split=False
            while frontier:
                u,v=frontier.pop()
                if u!=v and (u in observed or v in observed):
                    split=True
                    break
                for row in rows:
                    pair=row[u],row[v]
                    if pair not in seen:
                        seen.add(pair)
                        frontier.append(pair)
            assert (labels[i]!=labels[j])==split, (x,labels,i,j)


def exercise(exe,proof,counts,examples):
    source=list(cases())
    raw=check_output([exe],input='\n'.join(source)+'\n',text=True,timeout=90).splitlines()
    assert len(raw)==4*len(source)
    max_joint=0
    for serial,line in enumerate(source):
        x=decode(line)
        n,rows,goal=x
        header,same,extra,shallow=raw[4*serial:4*serial+4]
        rounds,k,*labels=map(int,header.split())
        assert 1 <= rounds <= n and len(labels)==n and len(set(labels))==k
        partition_ok(x, labels)
        counts['worlds']+=1
        counts[f'n={n}']+=1
        counts['rounds max']=max(counts['rounds max'], rounds)
        mutated=rows[0]+rows[1]
        mutated[0]=(mutated[0]+1)%n
        one_edit=encode(n,mutated,goal)
        for label,other in [('base',same),('extra',extra),('shallow',shallow),('onecell',one_edit)]:
            y=decode(other)
            if label in ('base','extra'):
                assert n <= y[0] <= 2*n
                if label=='base':
                    assert y[0]==n
                assert y[-1]==[v if v<n else y[0] for v in goal]+[y[0]]*(y[0]-n)
            outcome,size=exact(x,y)
            max_joint=max(max_joint,size)
            if label in ('base','extra'):
                assert outcome=='=',(line,other,outcome)
            counts[label+' changed']+=other!=line
            counts[label+' separated']+=outcome!='='
            counts[label+' tested']+=1
            if outcome!='=' and label not in examples:
                examples[label]=line,other,outcome
            result,work=proof.prove(line,other)
            assert 1 <= work <= 60000 and result==outcome,(line,other,result,outcome)
            if outcome!='=':
                assert proof.accepts(line,outcome)!=proof.accepts(other,outcome)
            if serial % 101==0:
                for budget in (0,1,3,7):
                    r,w=proof.prove(line,other,budget)
                    assert r in ('?',outcome) and 0<=w<=budget
                    counts['budget checks']+=1
    counts['max joint states']=max_joint
    assert len(source)==46800 and counts['shallow separated'] and counts['onecell separated']


def main(root,des):
    spec=importlib.util.spec_from_file_location('proof',root/'tests/invariant43/proof.py')
    proof=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(proof)
    counts=Counter()
    examples={}
    with TemporaryDirectory(dir=Path(__file__).resolve().parent) as work:
        p=Path(work)
        src=p/'check.boy'
        exe=p/'check'
        src.write_text(HARNESS)
        run([root/'build/goodboy','release',exe,root/'tools/experience43/questions/queue.boy',
             des/'edit.boy',src],check=True,cwd=p,timeout=60)
        exercise(exe,proof,counts,examples)
    for name,v in sorted(counts.items()):
        print(name,v)
    for label,(left,right,word) in examples.items():
        print(label,'witness',word,'before',left,'after',right)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3:
        raise SystemExit('python3 -B check.py ROOT DESIGNS')
    main(*(Path(s).resolve() for s in sys.argv[1:]))
