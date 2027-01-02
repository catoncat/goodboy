"""Sealed transfer and tests of laws on the previously seen problems."""
import importlib, itertools, json, platform, resource, sys, tempfile, time
from pathlib import Path
from statistics import median, geometric_mean
import laws, wide, second
from study import ROOT,HERE,E,sha,dig,fit_all,application,test_input,blocks
from learn import BUDGET,Limit

METHODS=['finite','runs','min-runs','delay','min-delay','upper','lower']
FROZEN=E/'laws-freeze.json'
def manifest():
    earlier=E/'revision-freeze.json'
    if second.manifest()!=json.loads(earlier.read_bytes()):raise ValueError('earlier freeze changed')
    files=[HERE/p for p in ('laws.py','third.py','wide.py','holdouts/last.py')]+[E/'laws.md']
    if dig(files[3])!=(E/'last.sha256').read_text().split()[0]: raise ValueError('sealed source changed')
    return dict(prior=dig(earlier),hashes={str(f.relative_to(ROOT)):dig(f) for f in files},
                budget=BUDGET,methods=METHODS,rounds=8)

def experiment(name,spec,seed,folder):
    k,query,s,step,ordinary,sample,note=spec
    if name in ['optimum','transfer']: ordinary=wide.widen(name,ordinary)
    row=dict(name=name,note=note,k=k,seed=seed,platform=platform.platform(),manifest=dig(FROZEN),
             trials={},programs={},samples=[],reused={})
    src={'ordinary':ordinary}
    def add(label,result,started):
        if result is None:return
        prog,layout=result
        timing=time.process_time()-started
        same=next((p for p in src if src[p]==prog),None)
        if same: row['reused'][label]=dict(alias=same,emit_s=timing);return
        src[label]=prog
        row['programs'][label]=dict(layout=layout,emit_s=timing)
    for method in METHODS:
        a=laws.fit(k,query,s,step,method)
        row['trials'][method]=a
        if a['status']=='certified':
            t=time.process_time()
            try: add(method,laws.emit(a),t)
            except Limit as e:
                a['lowering_limit']=str(e);continue
            if method=='finite':
                for merge in (True,False):
                    t=time.process_time()
                    add('shared' if merge else 'direct',laws.block(a['machine'],merge),t)
    if name=='last':
        row['controls']=fit_all(k,query,s,step,['absolute','breadth','random0','random1','random2'])
    apps={}
    for label,prog in src.items():
        apps[label],b=application(folder,label,prog)
        b.pop('text')
        (E/f'law-{name}-{label}.boy').write_text(prog)
        row['programs'].setdefault(label,{})['artifact']=b
    short=[w for n in range(5) for w in itertools.product(range(k),repeat=n)]
    for mode in range(3):
        seq=sample(seed+mode+10,277,mode)
        short.extend(seq[:j] for j in range(1,278))
    row['sanity']=blocks(folder,apps,test_input(k,query,s,step,short),1,seed)
    row['short_checks']=len(short)
    for mode in range(3):
        sizes=[18701,27979,37889,53927,69127,91199]
        inp=test_input(k,query,s,step,(sample(seed+mode*313+i+221,n,mode) for i,n in enumerate(sizes)))
        if len(inp[0])!=sum(sizes)+len(sizes):raise ValueError('sample length')
        row['samples'].append(dict(sizes=sizes,mode=mode,stdin=sha(inp[0]),stdout=sha(inp[1]),
                            runs=blocks(folder,apps,inp,8,seed+mode)))
    row['driver_high_water_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    return row

def report(r):
    print('task',r['name'],r['note'])
    for name,a in {**r['trials'],**r.get('controls',{})}.items():
        b=a.get('bound',{}); m=a['metrics']
        print(name,a['status'],'width',b.get('minimum_additive_controls',b.get('min_width',len(a.get('labels',[])))),
              'queries',m['queries'],'symbols',m['symbols'],'eq',m['equivalence'],
              'edges',sum(v['edges'] for v in a['checker']),'CPU ms',round(1000*a['cpu_s'],3),
              'bound ms',round(1000*a.get('bound_cpu_s',0),3))
    print('reused',r['reused'],'short checks',r['short_checks'])
    for name,b in r['programs'].items():
        times=[];ratios=[];wins=0
        for v in r['samples']:
            z=v['runs'];times+=z[name]
            pairs=[x['cpu_us']/y['cpu_us'] for x,y in zip(z['ordinary'],z[name],strict=True)]
            ratios.append(median(pairs));wins+=sum(x>1 for x in pairs)
        print(name,'emit ms',round(b.get('emit_s',0)*1000,2),'build ms',round(b['artifact']['build']['cpu_us']/1000,2),
              'bytes',b['artifact']['bytes'],'CPU us',round(median(z['cpu_us'] for z in times)),
              'wall us',round(median(z['wall_ns'] for z in times)/1000),'RSS KiB',round(median(z['rss_bytes'] for z in times)/1024),
              'ratios',*(round(x,4) for x in ratios),'mean',round(geometric_mean(ratios),4),'wins',wins,'/24')
    print('driver high water KiB',r['driver_high_water_bytes']//1024)

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='freeze':
        f=manifest()
        with FROZEN.open('x') as out:json.dump(f,out,indent=2)
        print(dig(FROZEN))
    elif mode=='test':
        if manifest()!=json.loads(FROZEN.read_bytes()):raise ValueError('freeze mismatch')
        seed=int(dig(FROZEN)[:16],16)
        for name in ['last','strings','graph','optimum','transfer']:
            print('begin',name,flush=True)
            spec=importlib.import_module('holdouts.'+name).make()
            with tempfile.TemporaryDirectory(prefix='gb-laws-') as tmp:
                r=experiment(name,spec,seed,Path(tmp))
            (E/f'laws-{name}.json').write_text(json.dumps(r,separators=(',',':'))+'\n')
            report(r);sys.stdout.flush()
    elif mode=='report':
        for arg in sys.argv[2:]:report(json.loads(Path(arg).read_bytes()))
