"""Infer a repeated tile in raw wires, grow it by one cell and validate it."""
from itertools import product
from collections import deque
from pathlib import Path
from time import perf_counter_ns
from subprocess import check_output,run
from tempfile import TemporaryDirectory
import sys, csv

def primitive(code):
    # A wire reads any source cell with a synthesized unary truth table.
    return code//2,tuple(((i if code<12 else 0)^code)&1 for i in range(2))
def motif(whole):
    for n in range(1,len(whole)+1):
        if len(whole)%n:continue
        tile=whole[:n]
        if all(0<=p<n for p,t in tile)and all((p+j*n,t)==whole[j*n+i] for j in range(len(whole)//n) for i,(p,t) in enumerate(tile)):
            return tile
    raise ValueError('no repeated substructure')

def extend(tile):
    # Preserve existing local behaviour on the original alphabet only.
    # Each old output has an unknown response to the novel value. The new
    # output may read ANY local input through ANY 3-entry truth table.
    n=len(tile)+1
    for tails in product(range(n),repeat=n-1):
        front=tuple((x,f+(z,))for (x,f),z in zip(tile,tails))
        for x in range(n):
            for unary in product(range(n),repeat=n):
                yield front+((x,unary),)
def rewrite(rule,row):
    return tuple(f[row[j]] for j,f in rule)
def first_difference(left,right):
    # A completely independent simultaneous automaton over actual image
    # tuples. An empty string witnesses a failure on the empty word.
    n=len(left[-1]); ident=tuple(range(n)); root=(ident,ident)
    queue=deque([(root,'')]); visited={root}
    while queue:
        (a,b),word=queue.popleft()
        if (a==left[-1])!=(b==right[-1]):return word
        for i in range(len(left)-1):
            p,q=left[i],right[i]
            new=(tuple(p[j]for j in a),tuple(q[j]for j in b))
            if new not in visited:
                visited.add(new);queue.append((new,word+chr(97+i)))
    return None
def law(rule):
    # Derive an input/output label correspondence from the discovered wires.
    # Do not require a bijection when generating candidates.
    n=len(rule)
    image=[None]*n
    for output,(source,_)in enumerate(rule):
        if image[source]is not None:return None
        image[source]=output
    if not all(tuple(image)==f for x,f in rule):return None
    return tuple(image)
def grow(rule,n):
    # Repeat a final local identity source using the same value mapping,
    # appending the fresh output symbol to every unary table.
    size=len(rule)
    assert rule[-1][0]==size-1 and all(f[-1]==size-1 for i,f in rule)
    assert all(rule[-1][1]==f for _,f in rule)
    return tuple((i,f+tuple(range(size,n))) for i,f in rule)+tuple((i,rule[-1][1]+tuple(range(size,n)))for i in range(size,n))
def raw_check(log):
    for line in log.splitlines():
        parts=line.split()
        if parts[0]!='cut': continue
        x,remain,code,y,witness=map(int,parts[1:])
        rows=lambda z:tuple(tuple((z>>(2*j+i))&1 for i in range(2))for j in range(3))
        inp=sum(rows(x),())
        outputs=tuple(v for v in (primitive(code//(14**k)%14)for k in range(6)))
        got=tuple(f[inp[i]] if i<6 else f[0] for i,f in outputs)
        assert got==sum(rows(y),())
        contrast=''.join('ab'[int(v)]for v in bin(witness)[3:])
        assert first_difference(rows(x),rows(y))==contrast
def run_all(root,out):
    out.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory()as d:
        exe=Path(d)/'discover'
        run([root/'build/goodboy','release',exe,Path(__file__).with_name('discover.boy')],check=True)
        t=perf_counter_ns()
        log=check_output([exe],text=True)
        print('native ms',round((perf_counter_ns()-t)/1e6,3))
    (out/'raw.log').write_text(log)
    raw_check(log)
    for line in log.splitlines():
        if not line.startswith('keep '):continue
        cells=[primitive(int(x))for x in line.split()[2:]]
        tile=motif(cells)
        print('raw',line,'minimal motif length',len(tile),tile)
        if all(x==i and f==(0,1)for i,(x,f) in enumerate(cells)): continue
        assert len(tile)==2
        t=perf_counter_ns()
        candidates=list(extend(tile))
        print('extensions',len(candidates))
        rows=list(product(range(3),repeat=3))
        seen=0; checks=0
        with (out/'growth.csv').open('w')as f:
            wr=csv.writer(f,lineterminator='\n')
            wr.writerow('ordinal world before after rejected_program rejected_result word'.split())
            for original in product(rows,repeat=3):
                seen+=1
                fresh=[];bad=None
                for rule in candidates:
                    checks+=1
                    pattern=tuple(rewrite(rule,row) for row in original)
                    word=first_difference(original,pattern)
                    if word is None:fresh.append(rule)
                    elif not bad:bad=(rule,pattern,word or '_')
                if bad:wr.writerow([seen,original,len(candidates),len(fresh),*bad])
                candidates=fresh
            print('lift',seen,'worlds',checks,'checks',len(candidates),'survivors','ms',round((perf_counter_ns()-t)/1e6,3))
            for rule in candidates:
                print('rule',rule,'state correspondence',law(rule))
    return candidates
if __name__=='__main__':
    run_all(*map(lambda x:Path(x).resolve(),sys.argv[1:]))
