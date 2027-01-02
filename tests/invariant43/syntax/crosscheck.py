"""Different traversal. Grow output programs one cell at a time, using
existential constraints peeled from the full language equivalence relation."""
from lift import first_difference
from itertools import product
from collections import Counter
from pathlib import Path
import sys

def verify(mode):
    records=list(product(range(2),repeat=6))
    worlds=[tuple(bits[i:i+2] for i in range(0,6,2))for bits in records]
    if mode=='full':
        pairs=[{s for s,w in zip(records,worlds)if first_difference(t,w) is None} for t in worlds]
    else:
        from judge import reference
        labels=[reference('2 2 '+' '.join(map(str,bits)))for bits in records]
        pairs=[{s for s,y in zip(records,labels)if x==y}for x in labels]
    next_prefix=[None]+[[{s[:k]for s in ys}for ys in pairs]for k in range(1,7)]
    def read(op,x):return ((x[op//2] if op<12 else 0)^(op%2))
    table=[[read(op,s)for s in records]for op in range(14)]
    widths=Counter()
    def extend(prefix,obs):
        k=len(prefix); widths[k]+=1
        if k==6:yield prefix;return
        for op,r in enumerate(table):
            vals=[]
            for x,v,choices in zip(obs,r,next_prefix[k+1]):
                new=x+(v,)
                if new not in choices:break
                vals.append(new)
            else:yield from extend(prefix+(op,),vals)
    solutions=list(extend((),[()]*64))
    print(mode,'prefix widths',sorted(widths.items()),'solutions',len(solutions),'first',solutions[:4])
    return set(solutions)
if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions required')
    root,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
    sys.path.insert(0,str(root/'tests/experience43'))
    full=verify('full')
    expected={tuple(map(int,s.split()[2:]))for s in (out/'raw.log').read_text().splitlines()if s.startswith('keep')}
    assert full==expected
    shorter=verify('shortlex')
    print('extra programs passing shortlex alone',len(shorter-full))
