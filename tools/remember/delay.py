"""Invent states from hypothetical continuations, including ones no prefix represents.

A coordinate j is the value left over if the next j letters went missing.
Learn both the number of such coordinates and the offsets connecting them.
"""
from learn import BUDGET,Limit,MASK
from collections import deque
import time,itertools,random

def step(weights,q,c):
    row=weights[c]
    # q[0] is always live in a dense candidate. None denotes minus infinity.
    nxt=[]
    for j,w in enumerate(row):
        choices=[]
        if j+1<len(q) and q[j+1]!=None: choices.append(q[j+1])
        if q[0]!=None and w!=None: choices.append(q[0]+w)
        nxt.append(max(choices) if choices else None)
    best=max(v for v in nxt if v!=None)
    return tuple(x-best if x!=None else None for x in nxt),best

def validate(k,initial,transition,machine,log):
    first=initial,(0,)
    prev={first:None};queue=deque([first]);cache={}
    ref=dict(edges=0,expanded=0)
    log.append(ref)
    while queue:
        pair=queue.popleft()
        old,q=pair
        ref['expanded']+=1
        for c in range(k):
            if (q,c) not in cache: cache[q,c]=step(machine,q,c)
            new,d=cache[q,c]
            want,value=transition(old,c);ref['edges']+=1
            if value&MASK!=d&MASK:
                rev=[c]
                while prev[pair]:
                    pair,s=prev[pair];rev.append(s)
                return tuple(reversed(rev))
            p=want,new
            if p not in prev:
                if len(prev)>=BUDGET['products']: raise Limit('products')
                prev[p]=pair,c;queue.append(p)
    ref.update(complete=True,normalized=len(cache)//k)
    return None

def envelope(k,query,probes,max_width):
    # Every shift has an exact independent upper bound. At that bound,
    # check that every observed target has at least one supporting term.
    # If no full envelope fits, no subset or alternative bias can fit either.
    tape=[tuple(query(s[j:]) for j in range(max_width)) for s in probes]
    weights=[];supports=[];width=1
    for x in range(k):
        targets=[query((x,)+s) for s in probes]
        limits=[min(y-row[j] for y,row in zip(targets,tape)) for j in range(max_width)]
        choices=[]
        for target,row in zip(targets,tape):
            choices.append([j for j,w in enumerate(limits) if row[j]+w==target])
            if not choices[-1]:
                return None,dict(symbol=x,suffix=probes[len(choices)-1],target=target,
                                 upper=max(row[j]+w for j,w in enumerate(limits)))
            width=max(width,1+choices[-1][0])
        weights.append(limits);supports.append(choices)
    full=[row[:width] for row in weights]
    sparse=[]
    for j,choices in enumerate(supports):
        used=set()
        todo=[{i for i in s if i<width} for s in choices]
        while todo:
            i=max(range(width),key=lambda t:sum(t in s for s in todo))
            used.add(i)
            todo=[s for s in todo if i not in s]
        sparse.append([w if i in used else None for i,w in enumerate(full[j])])
    return (full,sparse),None

def learn(k,answer,judge,policy='guided',seed=0,cap=16):
    start=time.process_time()
    metrics=dict(queries=0,symbols=0,equivalence=0)
    probes=[()];cache={};trace=[];rng=random.Random(seed)
    out=dict(metrics=metrics,probes=probes,trace=trace,policy=policy,cap=cap)
    def query(w):
        if w not in cache:
            if metrics['queries']>=BUDGET['queries']: raise Limit('queries')
            if metrics['symbols']+len(w)>BUDGET['symbols']: raise Limit('symbols')
            metrics['symbols']+=len(w);metrics['queries']+=1
            cache[w]=answer(w)
        return cache[w]
    seq=(s for i in itertools.count(1) for s in itertools.product(range(k),repeat=i))
    try:
        while metrics['equivalence']<BUDGET['equivalence']:
            result,error=envelope(k,query,probes,cap)
            if result==None:
                out.update(status='refuted-family',failure=error);break
            full,sparse=result
            metrics['equivalence']+=1
            word=judge(full)
            trace.append(dict(width=len(full[0]),probes=len(probes),queries=len(cache)))
            if word==None:
                out.update(status='certified',machine=full)
                if full!=sparse and metrics['equivalence']<BUDGET['equivalence']:
                    metrics['equivalence']+=1
                    if judge(sparse)==None:
                        out.update(machine=sparse,dense=full)
                break
            if policy=='guided':
                trace[-1]['word']=word
                n=len(probes)
                for i in range(1,len(word)):
                    s=word[i:]
                    if s not in probes: probes.append(s)
                assert len(probes)>n
            elif policy=='breadth': probes.append(next(seq))
            else:
                w=()
                while w in probes: w=tuple(rng.randrange(k) for _ in range(rng.randint(1,12)))
                probes.append(w)
        else: raise Limit('equivalence')
    except Limit as e: out.setdefault('status','limit-'+str(e))
    out['cpu_s']=time.process_time()-start
    return out

def emit(m):
    width=len(m[0])
    if any(abs(w)>(1<<24) for row in m for w in row if w!=None): raise Limit('integer range')
    small='(0 - 1152921504606846976)'
    arms=[]
    for x,row in enumerate(m):
        definitions=[];commit=[]
        for j,w in enumerate(row):
            shift=f'v{j+1}' if j+1<width else None
            push=('v0'+(f' + {w}' if w>0 else f' - {-w}' if w<0 else '')) if w!=None else None
            expr=f'bigger({shift}, {push})' if shift and push else (shift or push or small)
            definitions.append(f'let h{j} = {expr};')
            commit.append(f'v{j} = h{j};')
        arm=(f'if x == {x}u ' if x+1<len(m) else '')+'{\n                '
        arms.append(arm+'\n                '.join(definitions+commit)+'\n            }')
    last='v0'
    for i in range(1,width): last=f'bigger({last}, v{i})'
    source='''fn bigger(a: int, b: int) -> int { if a > b { return a; } return b; }
fn main() {
    while true {
        let line = read_line();
        if eof() { break; }
        var v0 = 0;
        '''+'\n        '.join(f'var v{i} = {small};' for i in range(1,width))+'''
        each i in len(line) {
            let x = line[i] - 48u;
            if x >= '''+str(len(m))+'''u { panic("bad symbol"); }
            '''+' else '.join(arms)+'''
        }
        print(show(u32('''+last+''')));
    }
}
'''
    return source,dict(width=width,addends=[sum(w!=None for w in row) for row in m])

def backward(m):
    # Expand the first transition, then each mandatory countdown until the
    # next free state. Only the final result is observed by this driver.
    width=len(m[0])
    cases=[]
    for j,row in enumerate(m):
        options=[]
        for i,w in enumerate(row):
            if w!=None:
                options.append('tail'+str(i)+(f' + {w}' if w>0 else f' - {-w}' if w<0 else ''))
        expr=options[0]
        for e in options[1:]:expr='bigger('+expr+', '+e+')'
        cases.append((f'if x == {j}u ' if j+1<len(m) else '')+'{ value = '+expr+'; }')
    return '''fn bigger(a: int, b: int) -> int { if a > b { return a; } return b; }
fn main() {
    while true {
        let line = read_line();
        if eof() { break; }
        '''+'\n        '.join(f'var tail{i} = 0;' for i in range(width))+'''
        var t = len(line);
        while t > 0u {
            t = t - 1u;
            let x = line[t] - 48u;
            if x >= '''+str(len(m))+'''u { panic("bad symbol"); }
            var value = 0;
            '''+' else '.join(cases)+'''
            '''+'\n            '.join(f'tail{i} = tail{i-1};' for i in range(width-1,0,-1))+'''
            tail0 = value;
        }
        print(show(u32(tail0)));
    }
}
'''
