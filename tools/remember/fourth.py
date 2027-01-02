"""Local vs global refinement of additive controls. Run serially in a fresh process."""
from pathlib import Path
from statistics import median,geometric_mean
import sys,tempfile,importlib,json,itertools,time,platform,resource
import tree,laws,third
from study import HERE,ROOT,E,dig,sha,fit_all,BUDGET,test_input,application,blocks

FROZEN=E/'branches-freeze.json'
def manifest():
    if third.manifest()!=json.loads(third.FROZEN.read_bytes()):raise ValueError('prior freeze changed')
    files=[HERE/'holdouts/application.py',HERE/'tree.py',HERE/'fourth.py',E/'branches.md']
    if dig(files[0])!=(E/'application.sha256').read_text().split()[0]:raise ValueError('seal mismatch')
    return dict(prior=dig(third.FROZEN),hashes={str(f.relative_to(ROOT)):dig(f) for f in files},
                budget=dict(BUDGET,states=512),policy=['focus','all','newest'],rounds=8)

def fits(name,k,f,s,step):
    # The original table implementation reads the common limit object.
    original=BUDGET.copy()
    try:
        BUDGET['states']=512
        labels=['guided']
        if name=='application':labels+=['breadth','random0','random1','random2']
        out=fit_all(k,f,s,step,labels)
        for mode in ('focus','all','newest'):
            out[mode]=tree.fit(k,f,s,step,mode,512)
        if name=='last':
            BUDGET['queries']=80000
            out['diagnostic']=fit_all(k,f,s,step,['guided'])['guided']
        for a in out.values():
            if a['status']=='certified' and 'bound' not in a:
                start=time.process_time()
                a['bound']=laws.distinguish(a)
                a['bound_cpu_s']=time.process_time()-start
        if len({a['bound']['minimum_additive_controls'] for a in out.values() if 'bound' in a})>1:
            raise ValueError('minimum state count disagrees')
        return out
    finally:
        BUDGET.update(original)

def experiment(name,spec,seed,folder):
    k,f,s,step,ordinary,sample,note=spec
    r=dict(name=name,k=k,note=note,manifest=dig(FROZEN),seed=seed,platform=platform.platform(),
           programs={},samples=[],reused={})
    r['trials']=fits(name,k,f,s,step)
    if name in ('last','application'):
        apps={}
        def add(label,pair,start):
            if not pair:return
            text,layout=pair
            elapsed=time.process_time()-start
            apps[label],b=application(folder,label,text);b.pop('text')
            (E/f'branches-{name}-{label}.boy').write_text(text)
            r['programs'][label]=dict(emit_s=elapsed,layout=layout,artifact=b)
        add('ordinary',(ordinary,{}),time.process_time())
        result=r['trials']['newest']
        if result['status']=='certified':
            t=time.process_time()
            add('newest',laws.emit(result),t)
            for merge in (True,False):
                t=time.process_time()
                add('shared' if merge else 'direct',laws.block(result['machine'],merge),t)
        words=[w for n in range(5) for w in itertools.product(range(k),repeat=n)]
        for mode in range(3):
            seq=sample(seed+mode+10,287,mode)
            words.extend(seq[:j] for j in range(1,288))
        r['short_checks']=len(words)
        r['sanity']=blocks(folder,apps,test_input(k,f,s,step,words),1,seed)
        for mode in range(3):
            sizes=[19211,27379,37369,53807,67777,93047]
            inp=test_input(k,f,s,step,(sample(seed+mode*331+i+271,n,mode) for i,n in enumerate(sizes)))
            if len(inp[0])!=sum(sizes)+len(sizes):raise ValueError('unexpected input length')
            r['samples'].append(dict(sizes=sizes,mode=mode,stdin=sha(inp[0]),stdout=sha(inp[1]),
                                runs=blocks(folder,apps,inp,8,seed+mode)))
    else:r['short_checks']=0
    r['driver_high_water_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    return r

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='freeze':
        obj=manifest()
        with FROZEN.open('x') as f:json.dump(obj,f,indent=2)
        print(dig(FROZEN))
    elif mode=='test':
        if manifest()!=json.loads(FROZEN.read_bytes()):raise ValueError('manifest mismatch')
        seed=int(dig(FROZEN)[:16],16)
        for name in ['application','last','strings','graph','optimum','transfer']:
            print('begin',name,flush=True)
            spec=importlib.import_module('holdouts.'+name).make()
            with tempfile.TemporaryDirectory(prefix='gb-branches-') as tmp:
                row=experiment(name,spec,seed,Path(tmp))
            (E/f'branches-{name}.json').write_text(json.dumps(row,separators=(',',':'))+'\n')
            third.report(row);sys.stdout.flush()
    elif mode=='report':
        for arg in sys.argv[2:]:third.report(json.loads(Path(arg).read_bytes()))
