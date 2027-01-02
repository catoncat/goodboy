"""Pre-registered cross-family challenge. No imports of holdouts until freeze is verified."""
from pathlib import Path
import sys,random,json,time,tempfile,resource,itertools,platform,importlib
from statistics import median,geometric_mean
from learn import MASK,learn,emit,execute,BUDGET
from judge import Check
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
E=ROOT/'evidence/memory'
sys.path.insert(1,str(ROOT/'tools/raw42'))
from discover import dig,sha,application,blocks

def prepare():
    sources=['tools/remember/'+p for p in ('learn.py','judge.py','overflow.py','study.py')]
    sources+=['tools/raw42/discover.py','tools/mag42/compare.py','evidence/memory/protocol.md']
    for line in (E/'sealed.sha256').read_text().splitlines():
        h,name=line.split()
        assert h==dig(ROOT/name)
        if name not in sources:sources.append(name)
    return dict(hashes={s:dig(ROOT/s) for s in sources},budget=BUDGET,rounds=8,
                trials=['absolute','breadth','random0','random1','random2','guided'])

def fit_all(k,query,start,step,labels):
    result={}
    for label in labels:
        relative=label!='absolute'
        policy=('guided' if label in ('absolute','guided') else 'breadth' if label=='breadth' else 'random')
        referee=Check(k,start,step,policy=='guided')
        fit=learn(k,query,referee,policy,int(label[-1]) if label.startswith('random') else 0,relative)
        fit['checker']=referee.archive
        if fit['status']=='certified':
            assert referee.archive[-1]['complete']
            assert all(execute(fit['machine'],h)==query(h)&MASK for h in fit['access'])
        result[label]=fit
    return result

def test_input(k,query,start,step,words):
    lines=[];expected=[]
    for w in words:
        w=tuple(w)
        assert all(0<=x<k for x in w)
        lines.append(bytes(48+x for x in w)+b'\n')
        state=start
        score=0
        for x in w:
            state,delta=step(state,x)
            score+=delta
        actual=query(w)
        if score&MASK!=actual&MASK: raise ValueError(('specification mismatch',len(w)))
        expected.append(str(actual&MASK)+'\n')
    return b''.join(lines),''.join(expected).encode()

def examine(task,work,labels,seed):
    k,query,start,step,baseline,sample,note=task
    trials=fit_all(k,query,start,step,labels)
    row=dict(k=k,note=note,trial=trials,build={},samples=[])
    # Only a certified hypothesis can enter program timing. Prefer the
    # specified active learner regardless of the outcome of the controls.
    apps={}
    apps['ordinary'],row['build']['ordinary']=application(work,'ordinary',baseline)
    guided=trials['guided']
    if guided['status']=='certified':
        text,layout=emit(guided['machine'])
        apps['learned'],row['build']['learned']=application(work,'learned',text)
        row['layout']=layout
    words=[s for n in range(5) for s in itertools.product(range(k),repeat=n)]
    # Every prefix of relatively short random words is also observed.
    for mode in range(3):
        w=sample(seed+mode,197,mode)
        words.extend(w[:i] for i in range(1,len(w)+1))
    tiny=test_input(k,query,start,step,words)
    row['checked']=len(words)
    row['sanity']=blocks(work,apps,tiny,1,seed)
    for mode in range(3):
        sizes=[17011,28019,40193,57347,73243,89131]
        inputs=test_input(k,query,start,step,
            (sample(seed+mode*113+i+841,n,mode) for i,n in enumerate(sizes)))
        assert len(inputs[0])==sum(sizes)+len(sizes)
        res=blocks(work,apps,inputs,8,seed+mode)
        row['samples'].append(dict(mode=mode,sizes=sizes,stdin=sha(inputs[0]),output=sha(inputs[1]),runs=res))
    return row

def show(name,row):
    print(name,row.get('note','negative control'))
    for label,t in row['trial'].items():
        m=t['metrics'];checks=t['checker']
        print(f"{label:9s} {t['status']:21s} states {len(t.get('machine',[])):4d} high {m['largest']:4d}",
              'calls',m['queries'],'chars',m['symbols'],'checks',len(checks),'product edges',
              sum(c['edges'] for c in checks),'CPU ms',round(1000*t['cpu_s'],2))
    if 'build' not in row:return
    print('layout',row.get('layout'),'verified',row['checked'])
    for key,a in row['build'].items():
        print(key,'build CPU us',a['build']['cpu_us'],'wall us',a['build']['wall_ns']//1000,
              'binary',a['bytes'],'source',len(a['text']))
    ratios=[]
    for r in row['samples']:
        for k,runs in r['runs'].items():
            paired=[x['cpu_us']/y['cpu_us'] for x,y in zip(r['runs']['ordinary'],runs)]
            if k=='learned':ratios.append(median(paired))
            print(r['mode'],k,*(round(median(v[f] for v in runs)/u) for f,u in
                [('cpu_us',1),('wall_ns',1000),('rss_bytes',1024)]),
                round(median(paired),4),sum(x>1.0 for x in paired),'/',len(paired))
    if ratios: print('equal weight ratio',round(geometric_mean(ratios),4))

def main():
    mode=sys.argv[1]
    if mode=='report':
        for f in sys.argv[2:]:
            r=json.loads(Path(f).read_bytes())
            show(r['name'],r)
        return
    if mode=='freeze':
        p=E/'cross-freeze.json'
        with p.open('x') as out: json.dump(prepare(),out,indent=1)
        print('manifest',dig(p))
        return
    assert mode=='test'
    preset=E/'cross-freeze.json'
    contract=json.loads(preset.read_bytes())
    if contract!=prepare(): raise ValueError('freeze changed')
    seed=int(dig(preset)[:16],16)
    for name in ('strings','graph','optimum','overflow'):
        print('begin',name,flush=True)
        if name=='overflow':
            from overflow import make
            row=dict(trial=fit_all(*make(),['guided']))
            assert row['trial']['guided']['status'].startswith('limit-')
        else:
            task=importlib.import_module('holdouts.'+name).make()
            with tempfile.TemporaryDirectory(prefix='gb-cross-') as d:
                row=examine(task,Path(d),contract['trials'],seed)
        row.update(name=name,manifest=dig(preset),seed=seed,system=platform.platform(),
                   driver_peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        (E/(name+'.json')).write_text(json.dumps(row,separators=(',',':'))+'\n')
        if row.get('layout'):
            (E/(name+'.boy')).write_text(row['build']['learned']['text'])
        show(name,row)
        sys.stdout.flush()

if __name__=='__main__': main()
