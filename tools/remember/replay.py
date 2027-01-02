"""Recheck archived controllers without fitting models or trusting reported minima."""
import importlib,json
import fourth,fresh,laws,third,wide
from study import E,dig,sha
from learn import MASK

def require(ok,reason):
    if not ok:raise ValueError(reason)

def finite(k,machine,initial,reference):
    """Recover the coarsest partition by fixed-point refinement on all outgoing edges."""
    n=len(machine)
    require(n and all(len(row)==k for row in machine),'shape')
    reached={0}
    todo=[0]
    for i in todo:
        for j,_ in machine[i]:
            require(0<=j<n,'control index')
            if j not in reached:reached.add(j);todo.append(j)
    require(len(reached)==n,'unused states')
    partition=[0]*n
    depth=0
    while True:
        ids={}
        refined=[]
        for row in machine:
            key=tuple((d&MASK,partition[j]) for j,d in row)
            refined.append(ids.setdefault(key,len(ids)))
        if refined==partition:break
        partition=refined;depth+=1
    require(len(set(partition))==n,'reducible states')
    def move(i,a):return machine[i][a]
    return verify(k,0,move,initial,reference),depth

def verify(k,start,move,initial,reference):
    todo=[(start,initial)]
    seen=set(todo)
    for i,p in todo:
        for x in range(k):
            j,d=move(i,x); q,w=reference(p,x)
            require(d&MASK==w&MASK,'reference disagreement')
            if (j,q) in seen:continue
            require(len(seen)<100000,'unclosed product')
            todo.append((j,q));seen.add((j,q))
    return len(seen)*k

def recurrence(k,fit,query,initial,step):
    # Use a sparse map of reachable positions. A transition either drifts
    # toward the left by one or takes a weighted edge from position zero.
    m=fit['machine'];width=len(m[0])
    require(all(len(r)==width and any(x is not None for x in r) for r in m),'empty edge')
    require(fit['polarity']==1,'expected an upper envelope')
    def move(q,a):
        after={}
        for i,v in q:
            if i:after[i-1]=max(after.get(i-1,v),v)
            else:
                for j,w in enumerate(m[a]):
                    if w is not None:after[j]=max(after.get(j,v+w),v+w)
        top=max(after.values())
        return tuple(sorted((j,y-top) for j,y in after.items())),top
    # The archived dense checker uses (0,) on the first step and a full
    # vector with inactive entries afterward. Retain that tag for counting,
    # then confirm separately that dropping it gives an equivalent program.
    def tagged(q,a):
        return move(((0,0),) if q is None else q,a)
    edges=verify(k,None,tagged,initial,step)
    minimal_start=verify(k,((0,0),),move,initial,step)
    require(edges-minimal_start in (0,k),'unexpected initial-state split')
    # Each short offset has a witness bounding its coefficient from above.
    # Even all the upper bounds together fall short at the displayed word.
    proof=fit['bound'];require(width==proof['min_width'],'claimed width')
    if width>1:
        bad=proof['blocked']; x=(bad['symbol'],);u=tuple(bad['suffix'])
        bounds=[]
        for j,w in enumerate(proof['bounding_suffixes']):
            w=tuple(w);bounds.append(query(x+w)-query(w[j:]))
        require(len(bounds)==width-1,'missing shorter offset')
        require(max(v+query(u[j:]) for j,v in enumerate(bounds))<query(x+u),'width obstruction')
    return edges

def check():
    data=json.loads(fresh.DATA.read_bytes())
    require(data['sources']==fresh.metadata(),'frozen inputs changed')
    require(set(data['cases'])==set(fresh.NAMES),'missing application')
    for name,record in data['cases'].items():
        k,query,initial,step,base,*_=importlib.import_module('holdouts.'+name).make()
        if name in ('optimum','transfer'):base=wide.widen(name,base)
        require(sha(base.encode())==record['hand']['source'],'hand code')
        if record['method']=='tree':
            raw=json.loads((E/f'branches-{name}.json').read_bytes())
            require(raw['manifest']==dig(fourth.FROZEN),'branch record')
            fit=raw['trials']['newest']; m=fit['machine']
            edges,depth=finite(k,m,initial,step)
            require(len(m)==fit['bound']['minimum_additive_controls'],'minimum')
            note=f'{len(m)} additive controls, all pairs separate within {depth} symbols'
            block=laws.block(m)
            require(bool(block)==record['blocks']['used'],'packing decision')
            source,layout=block or laws.emit(fit)
        else:
            raw=json.loads((E/f'laws-{name}.json').read_bytes())
            require(raw['manifest']==dig(third.FROZEN),'laws record')
            fit=raw['trials']['runs']
            edges=recurrence(k,fit,query,initial,step)
            note=f"{fit['bound']['min_width']} offset positions required"
            source,layout=laws.emit(fit)
        require(fit['status']=='certified' and fit['checker'][-1]['edges']==edges,'archived edges')
        require(source==(E/f'fresh-{name}.boy').read_text() and sha(source.encode())==record['product']['source'],'generated source')
        require(layout==record['layout'],'layout')
        require(len({b['stdin'] for b in record['batches']})==24,'repeated data')
        print(name,edges,'product edges verified,',note)
    print('All source and freeze digests checked for the six final programs.')

if __name__=='__main__':check()
