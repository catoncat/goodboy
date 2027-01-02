"""Check the frozen bank using only the Python 3 standard library."""
from array import array
from collections import Counter
from hashlib import sha256
from itertools import product
from operator import add, sub, mul
from pathlib import Path
from random import Random
import re
from time import process_time
from bank import problems

OPS = {'+': add, '-': sub, '*': mul, 'm': max, 'n': min}
GRID = list(product(range(-28,29), repeat=2))
LEAVES = dict(x=[x for x,y in GRID], y=[y for x,y in GRID],
              **{'0':[0]*len(GRID), '1':[1]*len(GRID)})
SMALL = [i for i,(x,y) in enumerate(GRID) if max(abs(x),abs(y))<=3]
POOL = [i for i,(x,y) in enumerate(GRID) if max(abs(x),abs(y))<=5]
rng = Random(510073)
PANELS = [rng.sample(POOL,12) for _ in range(64)]


def evaluate(expr):
    stack = []
    count = peak = 0
    issues = []
    for c in reversed(expr):
        if c in LEAVES:
            stack.append(LEAVES[c])
            continue
        count += 1
        left = stack.pop()
        if c == 'a':
            values = list(map(abs,left))
            if min(left)>=0 or max(left)<=0:
                issues.append('one-sided abs')
        else:
            right = stack.pop()
            values = list(map(OPS[c],left,right))
            if c in 'mn':
                if values == left or values == right:
                    issues.append('dead branch')
                elif min(sum(values[i]!=sub[i] for i in SMALL)
                         for sub in (left,right))<3:
                    issues.append('rare branch')
        peak = max(peak, max(values), -min(values))
        assert peak<10**9
        stack.append(values)
    assert len(stack)==1
    return stack.pop(), count, peak, issues


def check():
    start=process_time()
    checksum=sha256(Path(__file__).with_name('bank.py').read_bytes()).hexdigest()
    print('bank.py SHA-256',checksum)
    full, small = {}, {}
    signatures = [set() for _ in PANELS]
    warnings=0
    collisions=0
    for split in (1,2):
        base=problems(split,0)
        assert type(base) is list and len(base)>=70
        for seed in (0,1,42,2**32-1):
            trial=problems(split,seed)
            assert trial==problems(split,seed) and trial is not base
            assert trial[0]==base[0] and sorted(trial)==sorted(base)
            assert seed==0 or trial!=base
        categories=set()
        counts=Counter()
        peak=longest=0
        diversity, dependence, modes = [], [], []
        for j, item in enumerate(base):
            assert type(item) is tuple and len(item)==2
            cat,expr=item
            key=(split,j)
            categories.add(cat)
            assert re.fullmatch('[a-zA-Z_]+',cat)
            assert re.fullmatch('[xy01+*mna-]{1,75}',expr)
            vals,k,m,issues=evaluate(expr)
            counts[k]+=1
            peak=max(peak,m)
            longest=max(longest,len(expr))
            if j==0: assert 5<=k<=9
            if not 3<=k<=9:issues.append('operations '+str(k))
            digest=sha256(array('i',vals).tobytes()).digest()
            if digest in full: issues.append('duplicate '+str(full[digest]))
            full[digest]=key
            grid=tuple(vals[i] for i in SMALL)
            if grid in small: issues.append('small duplicate '+str(small[grid]))
            small[grid]=key
            freq=Counter(grid)
            mode=max(freq.values())
            lines=min(sum(len(set(grid[i*7:i*7+7]))>1 for i in range(7)),
                      sum(len(set(grid[i::7]))>1 for i in range(7)))
            if len(freq)<8 or mode>21 or lines<4:
                issues.append('small '+str((len(freq),mode,lines)))
            if issues:
                print('Review', key,issues)
                warnings+=1
            diversity.append(len(freq))
            modes.append(mode)
            dependence.append(lines)
            for panel,seen in zip(PANELS,signatures):
                sig=tuple(vals[i] for i in panel)
                collisions+=int(sig in seen)
                seen.add(sig)
        harder=sum(counts[k] for k in range(5,10))
        assert 2*harder>=len(base)
        print('Split',split,'size',len(base),'categories',len(categories),
              'operations',dict(sorted(counts.items())),'5-9',harder)
        print('  Max length',longest,'max absolute intermediate',peak)
        print('  7x7 min distinct',min(diversity),'max modal cells',max(modes),
              'min varying rows and columns',min(dependence))
    print('Unique full grid',len(full),'unique 7x7',len(small))
    print('64 panels of 12 distinct inputs in [-5,5]^2, repeated signatures',collisions)
    print('Review flags',warnings,'CPU seconds %.3f'%(process_time()-start))
    assert warnings==0 and collisions==0
    print('PASS')

if __name__=='__main__':
    check()
