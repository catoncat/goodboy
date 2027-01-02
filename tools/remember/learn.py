"""Infer an additive transducer from values and optional distinguishing words.

The synthesizer receives exactly two callables and an alphabet size. It never
opens a task module or inspects the reference implementation or its state.
"""
import itertools,random,time
from collections import deque

MASK=2**32-1
BUDGET=dict(queries=40000,symbols=800000,equivalence=96,states=256,products=100000)
class Limit(Exception): pass

def execute(machine,word):
    state=0
    value=0
    for c in word:
        state,amount=machine[state][c]
        value=(value+amount)&MASK
    return value

def learn(k,answer,judge,policy='guided',seed=0,relative=True):
    t=time.process_time()
    cache={};suffixes=[];log=[]
    metrics=dict(queries=0,hits=0,symbols=0,equivalence=0,largest=0)
    rng=random.Random(seed)
    breadth=(s for i in itertools.count(1) for s in itertools.product(range(k),repeat=i))
    def ask(word):
        if word in cache:
            metrics['hits']+=1
            return cache[word]
        if metrics['queries']>=BUDGET['queries']: raise Limit('queries')
        if metrics['symbols']+len(word)>BUDGET['symbols']: raise Limit('symbols')
        metrics['queries']+=1
        metrics['symbols']+=len(word)
        cache[word]=int(answer(word))&MASK
        return cache[word]
    def signature(word):
        v=ask(word)
        if relative:
            return tuple((ask(word+s)-v)&MASK for s in suffixes)
        return (v,)+tuple(ask(word+s) for s in suffixes)
    def close():
        heads=[()]
        ids={signature(()):0}
        transitions=[]
        for head in heads:
            row=[]
            for c in range(k):
                nxt=head+(c,)
                key=signature(nxt)
                if key not in ids:
                    if len(ids)>=BUDGET['states']: raise Limit('states')
                    ids[key]=len(heads)
                    heads.append(nxt)
                    metrics['largest']=max(metrics['largest'],len(heads))
                row.append((ids[key],(ask(nxt)-ask(head))&MASK))
            transitions.append(row)
        return heads,transitions
    def refine(word,reps,machine):
        # Substitute each predicted intermediate state with its representative
        # and ask what it does with the as-yet unconsumed suffix. Only the two
        # ends of the bisection interval need to disagree.
        trace=[(0,0)]
        for symbol in word:
            q,v=trace[-1]
            nxt,w=machine[q][symbol]
            trace.append((nxt,(v+w)&MASK))
        def hybrid(i):
            q,v=trace[i]
            a=reps[q]
            return (v+ask(a+word[i:])-ask(a))&MASK
        i,j=0,len(word)
        vi=hybrid(i)
        assert vi!=hybrid(j)
        while i+1<j:
            m=(i+j)//2
            if hybrid(m)==vi: i=m
            else: j=m
        a=reps[trace[i][0]]+(word[i],)
        b=reps[trace[j][0]]
        suffix=word[j:]
        assert suffix and suffix not in suffixes and signature(a)==signature(b)
        return suffix,dict(witness=word,split=i,collision=[a,b],
                           answers=[(ask(p+suffix)-ask(p))&MASK for p in (a,b)])
    result=dict(relative=relative,policy=policy,seed=seed,metrics=metrics,trace=log,tests=suffixes)
    try:
        if ask(())!=0: raise ValueError('nonzero empty observation')
        while True:
            if metrics['equivalence']>=BUDGET['equivalence']: raise Limit('equivalence')
            heads,machine=close()
            metrics['largest']=max(metrics['largest'],len(heads))
            metrics['equivalence']+=1
            witness=judge(machine)
            log.append(dict(states=len(heads),queries=metrics['queries']))
            if witness is None:
                result.update(status='certified',machine=machine,access=heads)
                break
            if policy=='guided':
                suffix,detail=refine(tuple(witness),heads,machine)
                log[-1].update(detail)
            elif policy=='breadth':
                suffix=next(breadth)
            elif policy=='random':
                suffix=()
                while not suffix or suffix in suffixes:
                    suffix=tuple(rng.randrange(k) for _ in range(rng.randint(1,12)))
            else: raise ValueError(policy)
            suffixes.append(suffix)
    except Limit as error:
        result['status']='limit-'+str(error)
    result['cpu_s']=time.process_time()-t
    return result

def emit(machine):
    # Compress state number and signed increments into one word where possible.
    # A constant label on every transition to a state allows direct output with
    # no separate score. Both choices are inferred solely from a certified graph.
    n=len(machine);k=len(machine[0])
    levels={0:0};q=deque([0]);potential=True
    while q:
        i=q.popleft()
        for v,delta in machine[i]:
            cost=(levels[i]+delta)&MASK
            if v not in levels: levels[v]=cost;q.append(v)
            elif cost!=levels[v]: potential=False
    assert len(levels)==n
    edges=[p for row in machine for p in row]
    bits=max(1,(n-1).bit_length())
    amounts=[((w+2**31)&MASK)-2**31 for _,w in edges]
    top=1<<(31-bits)
    tables=[]
    def array(var,vals):
        tables.append(f'let {var} = new u32[{len(vals)}u];')
        for i,x in enumerate(vals):
            if x: tables.append(f'{var}[{i}u] = {x&MASK}u;')
    step=[f'let pos = current * {k}u + x;']
    init='var current = 0u;'
    if potential:
        mode='terminal'
        array('edges',[q for q,_ in edges])
        array('value',[levels[q] for q in range(n)])
        step.append('current = edges[pos];')
        final='value[current]'
    else:
        init+=' var score = 0u;'
        final='score'
        if min(amounts)>=-top and max(amounts)<top:
            mode='packed'
            array('edges',[(delta<<bits)|q for q,delta in edges])
            step+=['let inst = edges[pos];',f'current = inst & {(1<<bits)-1}u;']
            step.append(f'score = score + (inst >> {bits}u);' if min(amounts)>=0 else
                        f'score = score + (((inst >> {bits}u) ^ {top}u) - {top}u);')
        else:
            mode='parallel'
            array('edges',[q for q,_ in edges])
            array('delta',[v for _,v in edges])
            step+=['current = edges[pos];','score = score + delta[pos];']
    source='''fn main() {
    '''+'\n    '.join(tables)+'''
    while true {
        let line = read_line();
        if eof() { break; }
        '''+init+'''
        each i in len(line) {
            let x = line[i] - 48u;
            if x >= '''+str(k)+'''u { panic("input outside alphabet"); }
            '''+'\n            '.join(step)+'''
        }
        print(show('''+final+'''));
    }
}
'''
    return source,dict(form=mode,counters=1 if potential else 2,states=n,
                       words=len(edges)+(n if potential else len(edges) if mode=='parallel' else 0),
                       reads_per_symbol=2 if mode=='parallel' else 1)
