"""Model-free synthesis and independent lower bounds for the learned controllers."""
import time
from itertools import product
import delay, recurrence, learn
from learn import BUDGET, MASK, Limit
from judge import Check

def distinguish(fit):
    """Every pair has the same experiment applied to both. No task oracle needed."""
    machine=fit['machine']
    n=len(machine)
    reached=set()
    for w in fit['access']:
        q=0
        for c in w: q=machine[q][c][0]
        reached.add(q)
    if reached!=set(range(n)): raise ValueError('incomplete reachability certificate')
    # A suffix is observable with the score at the start subtracted off.
    rows=[]
    for i in range(n):
        row=[]
        for w in fit['tests']:
            q=i; total=0
            for c in w:
                q,amount=machine[q][c]
                total+=amount
            row.append(total&MASK)
        rows.append(tuple(row))
    if len(set(rows))!=n: raise ValueError('two control states still indistinguishable')
    return dict(reached=n,experiments=len(fit['tests']),separated=n*(n-1)//2,
                minimum_additive_controls=n)

def repeated(k,ask,check,width=16):
    """One set of constant continuations, no counterexample-guided training."""
    start=time.process_time()
    probes=[()]+[(x,)*i for i in range(1,width) for x in range(k)]
    cache={};m=dict(queries=0,symbols=0,equivalence=0)
    out=dict(probes=probes,metrics=m,cap=width)
    def query(w):
        if w not in cache:
            if m['queries']>=BUDGET['queries']:raise Limit('queries')
            if m['symbols']+len(w)>BUDGET['symbols']:raise Limit('symbols')
            m['queries']+=1; m['symbols']+=len(w)
            cache[w]=ask(w)
        return cache[w]
    try:
        both,err=delay.envelope(k,query,probes,width)
        if not both:out.update(status='refuted-family',failure=err)
        else:
            dense,guess=both
            out.update(candidate=guess,dense=dense)
            m['equivalence']+=1
            word=check(guess)
            if word==None:out.update(status='certified',machine=guess)
            else:out.update(status='mismatch',word=word)
    except Limit as e:out.update(status='limit-'+str(e))
    out['cpu_s']=time.process_time()-start
    return out

def width_proof(k,ask,fit):
    """A finite interpolation obstruction to all shorter max-of-offset formulas."""
    machine=fit['machine']; probes=fit['probes']
    width=len(machine[0])
    if width==1:return dict(min_width=1)
    options,err=delay.envelope(k,ask,probes,width-1)
    if options:raise ValueError('no width lower bound from these probes')
    x=err['symbol']
    winners=[min(probes,key=lambda w:ask((x,)+tuple(w))-ask(tuple(w[j:]))) for j in range(width-1)]
    return dict(min_width=width,blocked=err,bounding_suffixes=winners)

def fit(k,f,start,step,method):
    if not 1<=k<=10 or f(())!=0:raise ValueError('require 1..10 symbols and empty score zero')
    checks=[]
    positive=method not in ('lower','min-runs','min-delay')
    def value(word): return f(word) if positive else -f(word)
    def reference(q,c):
        new,delta=step(q,c)
        return new,delta if positive else -delta
    if method=='finite':
        judge=Check(k,start,step)
        out=learn.learn(k,f,judge)
        checks=judge.archive
    elif method in ('upper','lower'):
        out=recurrence.learn(k,value,lambda m:recurrence.certify(k,start,reference,m,checks),cap=32)
    elif method in ('runs','min-runs','delay','min-delay'):
        search=repeated if 'runs' in method else delay.learn
        out=search(k,value,lambda m:delay.validate(k,start,reference,m,checks))
    else: raise ValueError('unknown method')
    out.update(method=method,checker=checks,polarity=1 if positive else -1)
    if out['status']=='certified':
        if not any(c.get('complete') for c in checks): raise ValueError('no certificate')
        t=time.process_time()
        if method=='finite':out['bound']=distinguish(out)
        elif 'runs' in method or 'delay' in method:out['bound']=width_proof(k,value,out)
        out['bound_cpu_s']=time.process_time()-t
    return out

def emit(fit):
    if fit['status']!='certified': raise ValueError(fit['status'])
    m=fit['machine']; method=fit['method']
    if method=='finite':return learn.emit(m)
    if method in ('upper','lower'):source,layout=recurrence.emit(m)
    else:source,layout=delay.emit(m)
    if fit['polarity']==-1:
        if source.count('print(show(u32(')!=1:raise ValueError('missing final observation')
        source=source.replace('print(show(u32(','print(show(0u - u32(')
    return source,layout

def chunks(m,width):
    # Compose a whole word starting from every possible state, accumulating
    # the actual output as we go. Factor out a translation shared by all states.
    n=len(m); k=len(m[0])
    groups={}; classes=[]; offsets=[]
    for w in product(range(k),repeat=width):
        transitions=[]
        for q in range(n):
            amount=0
            for x in w:
                q,a=m[q][x]
                amount+=a
            transitions.append((q,amount&MASK))
        base=transitions[0][1]
        key=tuple((q,(a-base)&MASK) for q,a in transitions)
        classes.append(groups.setdefault(key,len(groups)))
        offsets.append(base)
    return list(groups),classes,offsets

def block(m,merge=True):
    """Search by footprint only. Keep ordinary residual transitions for the tail."""
    n=len(m); k=len(m[0])
    bits=max(1,(n-1).bit_length())
    if k==1:return None
    for width in range(5,1,-1):
        if k**width>512 or n*k**width>32768: continue
        keys,ids,offsets=chunks(m,width)
        if len(keys)*n+len(ids)>4096 or len(ids)*n>8192:continue
        if not merge:
            keys=[tuple((q,(a+d)&MASK) for q,a in keys[i]) for i,d in zip(ids,offsets)]
        def pack(pairs,b):
            ans=[]
            for q,a in pairs:
                if a>=1<<(32-b):return None
                ans.append((a<<b)+q)
            return ans
        # Convert the common shift to the smallest unsigned transition in each
        # group. Fall back to ordinary emission on nonpackable signed output.
        if merge:
            adjusted=[min((a+d)&MASK for _,a in keys[i]) for i,d in zip(ids,offsets)]
            def recenter(row):
                shift=min(((b+2**31)&MASK)-2**31 for _,b in row)
                return tuple((q,(a-shift)&MASK) for q,a in row)
            keys=list(map(recenter,keys))
            offsets=adjusted
        body=pack([p for row in keys for p in row],bits)
        tail=pack([p for row in m for p in row],bits)
        tagbits=max(1,(len(keys)-1).bit_length())
        tags=pack(zip(ids,offsets),tagbits)
        if body is None or tail is None or (merge and tags is None): continue
        # Check the exact emitted layout including all wrap, tag and index bits.
        for w in range(k**width):
            for i in range(n):
                q=i; amount=0
                for c in range(width-1,-1,-1):
                    q,a=m[q][w//(k**c)%k];amount+=a
                g=tags[w]&((1<<tagbits)-1) if merge else w
                extra=tags[w]>>tagbits if merge else 0
                packed=body[g*n+i]
                if q!=packed&((1<<bits)-1) or amount&MASK!=(extra+(packed>>bits))&MASK:
                    raise ValueError('word identity failed')
        def array(name,data):
            return [f'let {name} = new u32[{len(data)}u];']+[
                f'{name}[{i}u] = {x}u;' for i,x in enumerate(data) if x]
        setup=array('groups',body)+array('single',tail)
        if merge:setup+=array('tags',tags)
        step=[];key='0u'
        for i in range(width):
            step.extend([f'let x{i} = line[p + {i}u] - 48u;',f'if x{i} >= {k}u {{ panic("bad symbol"); }}'])
            key=f'({key} * {k}u + x{i})'
        if merge:
            step.extend([f'let tag = tags[{key}];',f'out = out + (tag >> {tagbits}u);'])
            key=f'(tag & {(1<<tagbits)-1}u)'
        step.extend([f'let op = groups[{key} * {n}u + q];',f'q = op & {(1<<bits)-1}u;',
                     f'out = out + (op >> {bits}u);',f'p = p + {width}u;'])
        source='''fn main() {
    '''+'\n    '.join(setup)+'''
    while true {
        let line = read_line();
        if eof() { break; }
        var p = 0u;
        var out = 0u;
        var q = 0u;
        while len(line) - p >= '''+str(width)+'''u {
            '''+'\n            '.join(step)+'''
        }
        while p < len(line) {
            let x = line[p] - 48u;
            if x >= '''+str(k)+'''u { panic("bad symbol"); }
            let op = single[q * '''+str(k)+'''u + x];
            q = op & '''+str((1<<bits)-1)+'''u;
            out = out + (op >> '''+str(bits)+'''u);
            p = p + 1u;
        }
        print(show(out));
    }
}
'''
        return source,dict(width=width,distinct=len(ids),classes=len(keys),edges=len(body),
                           slots=len(body)+len(tail)+(len(tags) if merge else 0),checked=n*len(ids))
    return None
