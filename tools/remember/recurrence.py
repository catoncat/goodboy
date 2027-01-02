"""Learn a max-plus register update from whole-word values. No reference transitions.
Each register describes one continuation function, normalized at the empty word.
During inference all scores are mathematical integers for the queried short words.
"""
from collections import deque
import random,time,sys
from learn import BUDGET,Limit,MASK

def advance(machine,q,c):
    # q=(0,) for the empty history. All subsequent vectors have the full
    # dimension because every learned edge is finite.
    dest=machine[c]
    raw=tuple(max(v+w for v,w in zip(q,weights)) for weights in dest)
    d=max(raw)
    return tuple(x-d for x in raw),d

def certify(k,start,step,machine,log):
    s=(start,(0,))
    path={s:None}; todo=deque([s]);r=dict(edges=0,expanded=0);log.append(r)
    cache={}
    while todo:
        p=todo.popleft()
        r['expanded']+=1
        ref,q=p
        for x in range(k):
            if (q,x) not in cache: cache[q,x]=advance(machine,q,x)
            y,w=cache[q,x]
            other,amount=step(ref,x); r['edges']+=1
            if (amount&MASK)!=(w&MASK):
                word=[x]
                while path[p]:
                    p,a=path[p];word.append(a)
                r['mismatch']=len(word)
                return tuple(reversed(word))
            key=other,y
            if key in path: continue
            if len(path)>=BUDGET['products']: raise Limit('products')
            path[key]=p,x;todo.append(key)
    r['complete']=True
    return None

def construct(k,cost,tests,labels,cap):
    # Find coefficients for a row as a maximum of shifted earlier rows.
    # Every selected shift is the largest that never overshoots any test.
    # A row lacking coverage supplies a new coordinate, not a new threshold.
    def row(p):return tuple(cost(p+s)-cost(p) for s in tests)
    rows=[row(p) for p in labels]
    def cover(t):
        weights=[min(a-b for a,b in zip(t,r)) for r in rows]
        for j,target in enumerate(t):
            if all(r[j]+w<target for r,w in zip(rows,weights)): return None
        return weights
    for p in labels:
        for c in range(k):
            a=p+(c,)
            r=row(a)
            if cover(r)==None:
                if len(labels)>=cap: raise Limit('registers')
                labels.append(a)
                rows.append(r)
    machine=[]
    for c in range(k):
        updates=[]
        for p in labels:
            a=p+(c,)
            w=cover(row(a)); assert w!=None
            updates.append([v+cost(a)-cost(p) for v in w])
        machine.append(list(zip(*updates)))
    return machine

def learn(k,answer,check,cap=16,policy='guided',seed=0):
    rng=random.Random(seed);cache={}
    stats=dict(queries=0,symbols=0,equivalence=0)
    def cost(word):
        if word in cache: return cache[word]
        if stats['queries']>=BUDGET['queries']: raise Limit('queries')
        if stats['symbols']+len(word)>BUDGET['symbols']: raise Limit('symbols')
        stats['queries']+=1;stats['symbols']+=len(word)
        cache[word]=int(answer(word))
        return cache[word]
    import itertools
    seq=(s for i in itertools.count(1) for s in itertools.product(range(k),repeat=i))
    clock=time.process_time()
    tests=[()];labels=[()];trace=[]
    out=dict(metrics=stats,tests=tests,labels=labels,trace=trace,policy=policy)
    try:
        while stats['equivalence']<BUDGET['equivalence']:
            machine=construct(k,cost,tests,labels,cap)
            trace.append(dict(questions=len(tests),registers=len(labels),queries=stats['queries']))
            stats['equivalence']+=1
            word=check(machine)
            if word==None:
                out.update(status='certified',machine=machine);break
            if policy=='guided':
                trace[-1]['witness']=word
                previous=len(tests)
                for j in reversed(range(len(word))):
                    if word[j:] not in tests: tests.append(word[j:])
                assert previous<len(tests)
            elif policy=='breadth':
                tests.append(next(seq))
            else:
                w=()
                while w in tests:
                    w=tuple(rng.randrange(k) for _ in range(rng.randint(1,12)))
                tests.append(w)
        else: raise Limit('equivalence')
    except Limit as e:
        out['status']='limit-'+str(e)
    out['cpu_s']=time.process_time()-clock
    return out

def reduce_machine(m):
    # No task oracle is used here. Drop expressions only if there is a
    # surviving maximizer at every reachable normalized register vector.
    states=[(0,)];seen=set(states)
    for q in states:
        for x in range(len(m)):
            p,_=advance(m,q,x)
            if p not in seen:
                if len(seen)>=BUDGET['products']: raise Limit('products')
                states.append(p);seen.add(p)
    def shrink(weights):
        keep=set()
        supports=[]
        for q in states:
            terms=[v+w for v,w in zip(q,weights)]
            best=max(terms)
            s={j for j,t in enumerate(terms) if t==best}
            if len(s)==1: keep.update(s)
            supports.append(s)
        for s in sorted(supports,key=len):
            if not s&keep: keep.add(min(s))
        assert all(s&keep for s in supports)
        return [(j,weights[j]) for j in sorted(keep)]
    return [[shrink(col) for col in group] for group in m],len(states)

def emit(m,prune=True):
    n=len(m[0])
    if any(abs(x)>(1<<24) for tails in m for lane in tails for x in lane):
        raise Limit('integer-range')
    reduced,count=reduce_machine(m)
    if not prune:
        reduced=[[list(enumerate(col)) for col in group] for group in m]
    def mx(exprs):
        a=exprs[0]
        for b in exprs[1:]: a='higher('+a+', '+b+')'
        return a
    def term(i,w):
        return f'r{i}'+(f' + {w}' if w>0 else f' - {-w}' if w<0 else '')
    branches=[]
    for c,group in enumerate(reduced):
        cond=('if x == '+str(c)+'u ') if c+1<len(m) else ''
        body=[f'let t{j} = '+mx([term(i,w) for i,w in lane])+';' for j,lane in enumerate(group)]
        body+=[f'r{j} = t{j};' for j in range(n)]
        branches.append(cond+'{\n                '+'\n                '.join(body)+'\n            }')
    return '''fn higher(a: int, b: int) -> int { if a > b { return a; } return b; }
fn main() {
    while true {
        let line = read_line();
        if eof() { break; }
        var r0 = 0;
        '''+'\n        '.join(f'var r{i} = 0 - 1152921504606846976;' for i in range(1,n))+'''
        each i in len(line) {
            let x = line[i] - 48u;
            if x >= '''+str(len(m))+'''u { panic("bad symbol"); }
            '''+' else '.join(branches)+'''
        }
        print(show(u32('''+mx([f'r{i}' for i in range(n)])+''')));
    }
}
''',dict(normalized=count,registers=n,terms=[sum(map(len,row)) for row in reduced],
         dense=n*n,expressions=reduced)
