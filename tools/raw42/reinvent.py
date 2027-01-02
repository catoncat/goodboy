"""Second offline search. Separate the number of states from the work per event."""
from collections import Counter
from discover import (HERE, ROOT, dig, sha, word, transpose, literal, expression, mainbody, controls,
                      invoke, application, blocks, compute_oracle, requests, report)
import random, math, time, json, importlib, sys, tempfile
from pathlib import Path
from statistics import median
LIMIT=144

def primitive(row):
    mag=math.gcd(*row)
    if not mag: return ()
    if next(x for x in row if x)<0: mag=-mag
    return tuple(x//mag for x in row)

def factor(m,axis,budget,guided,rng,log):
    goal=transpose(m) if axis else m
    residual=goal
    parts=[]
    floor=rng.choice([35,50,60,65,75,90])
    while len(parts)<32 and len(log)<budget:
        tracks=[primitive(r) for r in residual]
        available=[t for t in tracks if t]
        if not available: break
        if guided:
            # An unresolved row may become identical in direction to many
            # other errors only after a subtraction. Build the dictionary anew.
            freq=Counter(available)
            peak=max(freq.values())
            piv=rng.choice([t for t,count in freq.items() if count==peak])
        else:
            piv=rng.choice(available)
        # Infer independent weights by consensus of the still-wrong coordinates.
        # Preserve zeros unless enough other errors would disappear.
        coeff=[]; changed=[]
        for r in residual:
            votes=Counter(a//b for a,b in zip(r,piv) if b and a and a%b==0)
            weight,n=votes.most_common(1)[0] if votes else (0,0)
            active=sum(bool(a or b) for a,b in zip(r,piv))
            if 100*n<floor*active: weight=0
            coeff.append(weight)
            changed.append(tuple(word(a-weight*b) for a,b in zip(r,piv)))
        if not any(coeff): raise ValueError('no progress')
        parts.append((tuple(coeff),piv))
        residual=changed
        log.append([axis,floor,len(parts),len(set(available)),sum(a!=0 for a in coeff),
                    sum(any(row) for row in residual),sha(str(piv).encode())[:12]])
    if any(any(row) for row in residual): return
    assert all(word(sum(u[a]*v[b] for u,v in parts)-goal[a][b])==0
               for a in range(64) for b in range(64))
    return parts

def sparse(steps):
    active=[[(i,u[x]) for i,(u,v) in enumerate(steps) if u[x]] for x in range(64)]
    capacity=max(map(len,active))
    return [[row[j] if j<len(row) else (0,0) for row in active] for j in range(capacity)]

def search(m,seed,guided):
    rng=random.Random(seed)
    log=[];found={};first=None
    s=time.process_time()
    while len(log)<LIMIT and any(any(row) for row in m):
        axis=len(log)%2 if not log else rng.randrange(2)
        parts=factor(m,axis,LIMIT,guided,rng,log)
        if not parts: continue
        if first==None: first=len(log)
        work=len(sparse(parts))
        if work>12: continue
        key=sha(str((axis,parts)).encode())
        found[key]=dict(width=len(parts),cost=len(parts)+3*work,axis=axis,steps=parts,
                        touches=work,sparse=sparse(parts))
    ordered=sorted(found.values(),key=lambda w:w['cost'])
    # Freeze a shortlist before any trial builds. Do not spend both builds on
    # equivalent renamings if the other orientation is available.
    keep=[]
    for cand in ordered:
        if keep and (cand['axis'],cand['width'],cand['touches'])==(keep[0]['axis'],keep[0]['width'],keep[0]['touches']): continue
        keep.append(cand)
        if len(keep)>=2: break
    return dict(first=first,attempts=log,solutions=len(found),cpu_s=time.process_time()-s,best=keep)

def emit(sol):
    init=[];labels={}
    def table(v):
        if v in labels: return labels[v]
        expr=expression(v)[0] if len(v)==64 else None
        if expr: return expr
        name='p'+str(len(labels))
        init.append(f'let {name} = new u32[{len(v)}u];')
        for i,a in enumerate(v):
            if a: init.append(f'{name}[{i}u] = {literal(a)};')
        labels[v]=name+'[x]'
        return labels[v]
    width=sol['width']
    if width==1:
        from discover import emit as scalar
        return scalar([(v,u) if sol['axis'] else (u,v) for u,v in sol['steps']])
    dense=tuple(v[x] for x in range(64) for _,v in sol['steps'])
    d=table(dense)[:-3]
    body=[];s=[]
    for lane in sol['sparse']:
        index,coefficient=map(tuple,zip(*lane))
        sub,amount=table(index),table(coefficient)
        cell='state['+sub+']'
        s.append(f'paid = paid + {cell} * {amount};' if sol['axis'] else
                 f'{cell} = {cell} + {amount};')
    term=f'{d}[x * {width}u + i]'
    if sol['axis']:
        body=s+[f'each i in {width}u {{ state[i] = state[i] + {term}; }}']
    else:
        body=[f'each i in {width}u {{ paid = paid + state[i] * {term}; }}']+s
    return mainbody('\n    '.join(init),f'let state = new u32[{width}u];','\n            '.join(body))

def attempt(mode,meta,work):
    for name,path in [('engine',HERE/'discover.py'),('second',HERE/'reinvent.py'),(mode,HERE/(mode+'.py'))]:
        assert dig(path)==meta[name]
    seed=int(meta['engine'][:16],16)
    src=importlib.import_module(mode)
    pair,ref,note=src.task(seed)
    oracle=compute_oracle(ref)
    driver=pair+'\nfn main() { each a in 64u { each b in 64u { print(show(charge(a,b))); } } }'
    codec,ext=application(work,'oracle',driver)
    _,dump=invoke([codec],b'',work)
    values=list(map(int,dump.splitlines()))
    m=[tuple(values[i:i+64]) for i in range(0,len(values),64)]
    if m!=oracle: raise ValueError('oracle mismatch')
    results=dict(problem=meta[mode],engine=meta['second'],pair=pair,note=note,extract=ext,
                 seed=seed,search={},artifacts={},mode=mode)
    programs=controls(pair)
    if mode in ('mystery','mystery2'):
        old=json.loads((ROOT/'evidence/v42'/(mode+'.json')).read_bytes())
        assert old['pair']==pair
        if old['choice']!='hist': programs['previous']=old['artifacts'][old['choice']]['text']
    for label in ['random','guided']:
        s=results['search'][label]=search(m,seed,label=='guided')
        for i,w in enumerate(s['best']):
            programs[label+str(i)]=emit(w)
    apps={}
    for label,text in programs.items():
        apps[label],results['artifacts'][label]=application(work,label,text)
    tiny=requests(oracle,src.events,seed+5021,[(i,i%3) for i in [0,1,2,7,33,117,398,911]],True)
    results['sanity']=blocks(work,apps,tiny,3,seed)
    del apps['pairs']
    calibration=requests(oracle,src.events,seed+311,[(51001,0),(60013,0),(71303,0),(88313,0)])
    scores=results['calibration']=blocks(work,apps,calibration,6,seed+43)
    def cpu(k): return median(x['cpu_us'] for x in scores[k])
    results['selected']={prefix:min([k for k in apps if k.startswith(prefix)],key=cpu,default='hist')
                         for prefix in ('random','guided')}
    results['choice']=min(apps,key=cpu)
    results['frozen']=sha(json.dumps([results['choice'],results['artifacts']]).encode())
    seed2=int(results['frozen'][:16],16)
    plan=[(14621,2),(31931,1),(43127,2),(63593,1),(79127,2),(103591,1)]
    test=requests(oracle,src.events,seed2,plan)
    results['blind']=dict(plan=plan,stdin=sha(test[0]),answer=sha(test[1]),runs=blocks(work,apps,test,12,seed2))
    return results

if __name__=='__main__':
    if sys.argv[1]=='demo':
        from mystery2 import task
        seed=int(dig(HERE/'discover.py')[:16],16)
        m=compute_oracle(task(seed)[1])
        for g in (False,True):
            s=search(m,seed,g)
            print(g,s['first'],[(w['width'],w['touches'],w['axis']) for w in s['best']])
        sys.exit(0)
    mode,out,manifest=sys.argv[1:]
    assert mode in ('mystery','mystery2','mystery3')
    with tempfile.TemporaryDirectory(prefix='gb-dict-') as d:
        rec=attempt(mode,json.loads(Path(manifest).read_bytes()),Path(d))
    Path(out).write_text(json.dumps(rec,separators=(',',':'))+'\n')
    Path(out).with_suffix('.boy').write_text(rec['artifacts'][rec['choice']]['text'])
    report(rec)
