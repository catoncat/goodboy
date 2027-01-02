"""Partition by experiments needed on a particular branch, not a rectangular table.

The learner gets only an alphabet, a value oracle and a black-box checker.
No task name, sample generator, reference states or algorithm enter the search.
"""
import time
from learn import BUDGET,Limit,MASK
from judge import Check
from laws import distinguish

def infer(k,answer,judge,mode='newest',limit=512):
    start=time.process_time()
    cache={}; metrics=dict(queries=0,symbols=0,equivalence=0,largest=0)
    def ask(w):
        if w not in cache:
            if metrics['queries']>=BUDGET['queries']:raise Limit('queries')
            if metrics['symbols']+len(w)>BUDGET['symbols']:raise Limit('symbols')
            metrics['queries']+=1;metrics['symbols']+=len(w)
            cache[w]=answer(w)&MASK
        return cache[w]
    def diff(w,t):return (ask(w+t)-ask(w))&MASK

    reps=[];root={};leaves=[];tests=[];log=[]
    def create(node,w):
        if len(reps)>=limit:raise Limit('states')
        node.update(q=len(reps));leaves.append(node);reps.append(w)
        metrics['largest']=len(reps)
    create(root,())
    def sift(w):
        node=root
        while 'q' not in node:
            a=diff(w,node['tail'])
            branch=node['options'].setdefault(a,{})
            if not branch:create(branch,w)
            node=branch
        return node['q']

    out=dict(method='finite',policy=mode,polarity=1,metrics=metrics,trace=log,tests=tests,limit=limit)
    if not 1<=k<=10 or ask(())!=0:raise ValueError('require 1..10 symbols and empty score zero')
    if mode not in ('newest','focus','all'):raise ValueError('unknown branching policy')
    try:
        while metrics['equivalence']<BUDGET['equivalence']:
            # Sifting a new word can add a new representative to this list.
            machine=[];incoming={}
            for p in reps:
                row=[]
                for x in range(k):
                    a=p+(x,)
                    q=sift(a);row.append((q,diff(p,(x,))))
                    if reps[q]!=a:incoming.setdefault(q,[]).append(a)
                machine.append(row)
            metrics['equivalence']+=1
            ce=judge(machine)
            log.append(dict(queries=len(cache),states=len(reps)))
            if ce is None:
                out.update(status='certified',machine=machine,access=reps)
                break
            # Bisect the first inconsistent splice between model and oracle.
            path=[(0,0)]
            for x in ce:
                i,b=path[-1];j,d=machine[i][x];path.append((j,(b+d)&MASK))
            def hybrid(i):
                q,v=path[i];return (v+diff(reps[q],ce[i:]))&MASK
            l=0;r=len(ce);v=hybrid(0)
            if not r or v==hybrid(r):raise ValueError('inconsistent counterexample')
            while l+1<r:
                i=(l+r)//2
                if hybrid(i)==v:l=i
                else:r=i
            t=ce[r:];focus=path[r][0]
            tests.append(t);before=len(reps)
            log[-1].update(word=ce,focus=focus,tail=t)
            # Always split the contradicted leaf. Elsewhere first inspect
            # up to one alphabet of the most recently admitted incoming
            # edges. Reclassify the whole leaf only if a split is witnessed.
            for q,alts in incoming.items():
                if q!=focus and mode=='focus':continue
                p=reps[q];d=diff(p,t)
                probe=alts[-k:] if q!=focus and mode=='newest' else alts
                if any(diff(a,t)!=d for a in probe):
                    child={'q':q};orig=leaves[q]
                    del orig['q']
                    orig.update(tail=t,options={d:child});leaves[q]=child
                    for a in alts:sift(a)
            if len(reps)<=before:raise ValueError('counterexample did not split a leaf')
        else:raise Limit('equivalence')
    except Limit as err:out.update(status='limit-'+str(err))
    out['cpu_s']=time.process_time()-start
    return out

def fit(k,query,start,step,mode='newest',limit=512):
    judge=Check(k,start,step)
    out=infer(k,query,judge,mode,limit)
    out['checker']=judge.archive
    if out['status']=='certified':
        t=time.process_time()
        out['bound']=distinguish(out)
        out['bound_cpu_s']=time.process_time()-t
    return out
