"""Research only. The selector can change costs but cannot create a permutation.

freeze: reuse saved measurements and freeze both searches.
transfer: same complete search on a third pair of implementations.
test: sample independent cases only after all selectors are written.
"""
from argparse import ArgumentParser
from pathlib import Path
import json, math, random, tempfile, time, platform, resource, sys
from statistics import median, geometric_mean
from lab import (Lab, Batch, HERE, ROOT, MASK, ACTIONS, controls, data, draw,
                 fit, losses, ratios, source_digest)

LABELS={1:'named',2:'raw',3:'bank'}
BUDGET=192
SOURCES=['lab.py','observe.h','circuit.h','probe.c','evolve.py',
         '../../runtime/order.c','../../runtime/order.h']

def make(r,k):
    if k<3: return draw(r,k)
    n=r.choice([4,8,12,16,24])
    return [n,r.getrandbits(32),r.choice([(1<<32)//n,r.getrandbits(32)]),
            r.choice([2,3,4,5]),r.choice([0,1,3,4,6,8,10,11,13,16,21,24]),
            r.choice([1,1,1,0x9e3779b9,r.getrandbits(32)|1]),
            r.choice([0,0,0,4,8,15,23]),r.randrange(8),r.randrange(8)]


def graft(r,k,p):
    # Splice an observation subgraph or one side of a feedback loop.
    q=make(r,k)
    if k==2:
        if r.random()<.5: return p[:4]+q[4:]
        return q[:4]+p[4:]
    a,b=sorted(r.sample(range(len(q)+1),2))
    return p[:a]+q[a:b]+p[b:]


def pad(c): return c+[0]*(16-len(c))


def search(lab,batches,train,kind,seed,repair):
    start=time.process_time()
    r=random.Random(seed)
    y=losses(train)
    all_ids=list(range(len(y)))
    archive=[]
    def propose(c,origin):
        archive.append((c,lab.observe(batches,kind,c),origin))

    def split(i,ids):
        _,vals,_=archive[i]
        cost,cut,flip=fit([vals[j] for j in ids],[y[j] for j in ids])
        return cost,i,cut,flip

    def decide(node,j):
        _,i,cut,flip=node
        return int((archive[i][1][j]>cut)^flip)

    def partition(node):
        parts=[[],[]]
        for j in all_ids: parts[decide(node,j)].append(j)
        return parts

    # Equal numbers of distinct program evaluations, including any duplicates.
    for _ in range(BUDGET//2 if repair else BUDGET):
        propose(make(r,kind),-1)
    best=min(split(i,all_ids) for i in range(len(archive)))
    desc=[]
    if repair:
        # Residuals allocate the next observation proposals. A correction is
        # only useful if it separates a failure without breaking more expensive
        # successes. Re-fit old observations inside the new subproblem too.
        groups=partition(best)
        weights=[sum(abs(y[j]) for j in g if side==int(y[j]>0))
                 for side,g in enumerate(groups)]
        active=[i for i,g in enumerate(groups) if g]
        for j in range(BUDGET//2):
            side=r.choices(active,weights=[.001+weights[i] for i in active])[0]
            g=groups[side]
            if j%8==0 or 'elite' not in locals() or prev!=side:
                elite=sorted(split(i,g) for i in range(len(archive)))[:5]
            prev=side
            parent=r.choice(elite)[1]
            if j%3==0: propose(make(r,kind),-1)
            else: propose(graft(r,kind,archive[parent][0]),parent)
        # Reassemble a two-level selector. Search splits with different error
        # patterns, not just the lowest loss. Prune unrewarding second reads.
        candidates=sorted(split(i,all_ids) for i in range(len(archive)))
        seen=set()
        for top in candidates:
            groups=partition(top)
            signature=tuple(groups[1])
            if signature in seen: continue
            seen.add(signature)
            leaves=[]
            loss=0.
            for side,g in enumerate(groups):
                const=min((0.,-1,0,0),(sum(y[j] for j in g),-1,0,1)) if g else (0.,-1,0,side)
                child=const
                if len(g)>=4:
                    cur=min(split(i,g) for i in range(len(archive)))
                    if cur[0]+.04<const[0]: child=cur
                leaves.append(child)
                loss+=child[0]+(.04 if child[1]>=0 else 0.)
            if loss < best[0]:
                best=loss,*top[1:]
                desc=leaves
            if len(seen)>=12: break

    _,idx,cut,flip=best
    code=archive[idx][0]
    right=[]
    for j in all_ids:
        b=decide(best,j)
        if desc: b=decide(desc[b],j) if desc[b][1]>=0 else desc[b][3]
        if b: right.append(j)
    if desc:
        code=pad(code)
        for _,i,c,f in desc: code+=pad(archive[i][0] if i>=0 else [])+[c&MASK,c>>32,f,0]
    winner=dict(code=code,cut=cut,flip=flip,kind=kind+(3 if desc else 0),
                loss=sum(y[j] for j in right)/len(y),right=right)
    assert len(archive)==BUDGET and len(code)<=56
    return dict(winner=winner,root=idx,leaves=desc,
                archive=[[origin,c] for c,_,origin in archive],cpu_s=time.process_time()-start)


def check_source(rec):
    for f,h in rec['source'].items():
        assert source_digest(HERE/f)==h,f


def make_batch(task):
    return [Batch(*x) for x in data(task%2,31007+task)]


def freeze(lab,args):
    base=json.loads(args.input.read_bytes())
    tasks=[0,1] if args.mode=='freeze' else [2]
    if tasks==[2]: check_source(base)
    out=dict(source={f:source_digest(HERE/f) for f in SOURCES},previous=source_digest(args.input),
             budget=BUDGET,platform=platform.platform(),build=lab.compile,results={})
    for task in tasks:
        batches=make_batch(task)
        if task==2:
            t=lab.measure(task,batches,controls(task),5,random.Random(9221+task))
        else:
            t=base['results'][task]['train']
        assert t['cases']==[[b.name,b.n,b.w,b.rev] for b in batches]
        row=out['results'][task]=dict(train=t,policies={})
        print('task',task,ACTIONS[task],'cases',len(batches),flush=True)
        for k,name in LABELS.items():
            for repair in (False,True):
                p=search(lab,batches,t,k,33109+task,repair)
                w=p['winner']
                if not repair and task<2 and k<3:
                    old=base['results'][task][name]['winner']
                    assert all(old[x]==w[x] for x in ('cut','flip','right','code'))
                label=name+('+' if repair else '')
                row['policies'][label]=p
                print(label,'vs left estimate',round(math.exp(-w['loss']),4),
                      'tree',bool(p['leaves']),'search ms',round(p['cpu_s']*1e3,2))
        del batches
    return out


def variants(row,task):
    return {**controls(task),**{k:p['winner'] for k,p in row['policies'].items()}}


def blind_test(lab,args):
    frozen=json.loads(args.input.read_bytes())
    extra=json.loads(args.transfer.read_bytes())
    check_source(frozen);check_source(extra)
    assert extra['previous']==source_digest(args.input)
    seed=int(source_digest(args.transfer)[:16],16)
    from blind import cases,transfer
    result=dict(freeze=source_digest(args.input),transfer=source_digest(args.transfer),
                blind=source_digest(HERE/'blind.py'),seed=seed,build=lab.compile,results={})
    for task in range(3):
        rows=frozen if task<2 else extra
        row=rows['results'][str(task)]
        samples=cases(task,seed+task) if task<2 else transfer(seed+task)
        batches=[Batch(*b) for b in samples]
        agents=variants(row,task)
        actual=lab.measure(task,batches,agents,9,random.Random(seed+task))
        print('blind task',task,ACTIONS[task],flush=True)
        ratios(actual)
        result['results'][task]=actual
        del batches
    return result


def report(records):
    for task,t in records['results'].items():
        print('task',task,'actions',ACTIONS[int(task)],'vs AUTO  wins  worst case (time vs AUTO)')
        for k,vals in t['ns'].items():
            ratio=[median(a)/median(b) for a,b in zip(t['ns']['auto'],vals,strict=True)]
            j=ratio.index(min(ratio))
            print(f'{k:7} {geometric_mean(ratio):.4f} {sum(x>1 for x in ratio):2}/{len(ratio)}',
                  t['cases'][j],round(1/ratio[j],3))
        oracle=geometric_mean(median(a)/min(median(l),median(r)) for a,l,r in zip(
             *[t['ns'][x] for x in ('auto','left','right')],strict=True))
        print('oracle excluding decisions',round(oracle,4))


if __name__=='__main__':
    parser=ArgumentParser()
    parser.add_argument('mode',choices=['freeze','transfer','test','report'])
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path,nargs='?')
    parser.add_argument('--transfer',type=Path)
    args=parser.parse_args()
    if args.mode=='report':
        report(json.loads(args.input.read_bytes()));sys.exit(0)
    with tempfile.TemporaryDirectory(prefix='gb-policy-') as d:
        lab=Lab(Path(d))
        result=blind_test(lab,args) if args.mode=='test' else freeze(lab,args)
        result['peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
        args.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
