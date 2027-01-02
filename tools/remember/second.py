"""Representation ablations on the same unlabelled query/check interface."""
from pathlib import Path
import sys,json,importlib,tempfile,platform
from statistics import median,geometric_mean
import recurrence,delay
from study import HERE,ROOT,E,dig,sha,fit_all,test_input,application,blocks,prepare
from learn import BUDGET,emit
from judge import Check

def manifest():
    files=['second.py','delay.py','recurrence.py','holdouts/transfer.py',
           '../../evidence/memory/revision.md']
    assert (E/'transfer.sha256').read_text().split()[0]==dig(HERE/'holdouts/transfer.py')
    assert json.loads((E/'cross-freeze.json').read_bytes())==prepare()
    return dict(prior=dig(E/'cross-freeze.json'),sources={p:dig(HERE/p) for p in files},
                methods=['absolute-free','coordinates','breadth','random0','random1','random2','guided'],
                budget=BUDGET,registers=32,delays=16)

def compare(task,folder,seed):
    k,f,s,step,ordinary,sample,note=task
    r=dict(k=k,note=note,trial={},build={},samples=[])
    src={'ordinary':ordinary}
    active=fit_all(k,f,s,step,['guided'])['guided']
    r['trial']['finite']=active
    if active['status']=='certified':
        src['finite'],active['layout']=emit(active['machine'])
    for name in ['coordinates','guided','breadth','random0','random1','random2']:
        checks=[]
        if name=='coordinates':
            result=recurrence.learn(k,f,lambda m:recurrence.certify(k,s,step,m,checks),cap=32)
            if result['status']=='certified':
                src['coordinates'],result['layout']=recurrence.emit(result['machine'])
        else:
            method='random' if name.startswith('random') else name
            def validator(m):
                w=delay.validate(k,s,step,m,checks)
                return w if w==None or method=='guided' else False
            result=delay.learn(k,f,validator,method,int(name[-1]) if method=='random' else 0)
            if result['status']=='certified' and method=='guided':
                src['forward'],result['layout']=delay.emit(result['machine'])
                src['backward']=delay.backward(result['machine'])
        result['checker']=checks
        r['trial'][name]=result
    apps={}
    for name,prog in src.items():
        apps[name],r['build'][name]=application(folder,name,prog)
    import itertools
    small=[w for n in range(5) for w in itertools.product(range(k),repeat=n)]
    for mode in range(3):
        seq=sample(seed+300+mode,261,mode)
        small.extend(seq[:i] for i in range(1,len(seq)+1))
    r['verified']=len(small)
    r['tiny']=blocks(folder,apps,test_input(k,f,s,step,small),1,seed)
    for mode in range(3):
        sizes=[17011,28019,40193,57347,73243,89131]
        inp=test_input(k,f,s,step,(sample(seed+mode*113+i+841,n,mode) for i,n in enumerate(sizes)))
        assert len(inp[0])==sum(sizes)+len(sizes)
        r['samples'].append(dict(sizes=sizes,mode=mode,stdin=sha(inp[0]),expected=sha(inp[1]),
                                 runs=blocks(folder,apps,inp,8,seed+mode)))
    return r

def report(r):
    print(r['task'],r['note'])
    for name,a in r['trial'].items():
        m=a['metrics']
        print(name,a['status'],'visits',m['queries'],m['symbols'],m['equivalence'],
              'checker edges',sum(t['edges'] for t in a['checker']),'ms',round(1000*a['cpu_s'],3),
              'width',len(a.get('labels',[])) if name=='coordinates' else len(a['machine'][0]) if name!='finite' and 'machine' in a else len(a.get('machine',[])))
    for name,b in r['build'].items():
        a=[];wins=0;rss=[];cpu=[];wall=[]
        for measurement in r['samples']:
            runs=measurement['runs']
            times=runs[name]
            pairs=[p['cpu_us']/q['cpu_us'] for p,q in zip(runs['ordinary'],times)]
            wins+=sum(x>1 for x in pairs)
            a.append(median(pairs))
            rss+= [v['rss_bytes']/1024 for v in times]
            cpu+= [v['cpu_us'] for v in times]
            wall+= [v['wall_ns']/1000 for v in times]
        print(name,'CPU us',round(median(cpu)),'wall us',round(median(wall)),
              'RSS KiB',round(median(rss)),'build us',b['build']['cpu_us'],'bytes',b['bytes'],
              'ratios',*(round(x,4) for x in a),'mean',round(geometric_mean(a),4),'wins',wins,'/24')

if __name__=='__main__':
    mode=sys.argv[1]
    path=E/'revision-freeze.json'
    if mode=='freeze':
        with path.open('x') as f: json.dump(manifest(),f,indent=2)
        print(dig(path))
    elif mode=='test':
        assert manifest()==json.loads(path.read_bytes())
        seed=int(dig(path)[:16],16)
        for name in ['transfer','optimum','strings','graph']:
            print('begin',name,flush=True)
            task=importlib.import_module('holdouts.'+name).make()
            with tempfile.TemporaryDirectory(prefix='gb-algebra-') as tmp:
                r=compare(task,Path(tmp),seed)
            r.update(task=name,seed=seed,manifest=dig(path),platform=platform.platform())
            (E/('revision-'+name+'.json')).write_text(json.dumps(r,separators=(',',':'))+'\n')
            for label,art in r['build'].items():
                if label not in ('ordinary','finite'):
                    (E/(name+'-'+label+'.boy')).write_text(art['text'])
            report(r);sys.stdout.flush()
    elif mode=='report':
        for arg in sys.argv[2:]:report(json.loads(Path(arg).read_bytes()))
