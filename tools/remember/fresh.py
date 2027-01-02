"""Fixed post-development policy. New inputs on each of 24 interleaved process pairs."""
import importlib, json, platform, random, statistics, subprocess, sys, tempfile
from pathlib import Path
import fourth, wide
from study import HERE,ROOT,E,dig,sha,test_input,application
from discover import invoke,run

CLI=ROOT/'tools/goodboy-memory'
SOURCE=Path(__file__).resolve()
DATA=E/'fresh.json'
NAMES=['last','application','strings','graph','optimum','transfer']

def fresh(name,seed,path):
    spec=HERE/'holdouts'/f'{name}.py'
    k,f,s,step,base,sample,note=importlib.import_module('holdouts.'+name).make()
    if name in ('optimum','transfer'):base=wide.widen(name,base)
    hand,build=application(path,'hand',base)
    build.pop('text')
    out=path/'generated'
    attempts=[]
    for method in ('tree','runs'):
        args=[CLI,'infer',spec,out,'--method',method]
        if method=='tree':args+=['--blocks']
        # This includes starting Python, constructing a program, compiling and validation.
        try:
            cost,_=invoke(args,b'',path)
            attempts.append(dict(method=method,cost=cost))
            break
        except RuntimeError as e:
            error=(path/'stderr').read_text().strip().splitlines()[-1]
            if out.exists() or not 'did not certify' in error:raise
            attempts.append(dict(method=method,error=error))
    if not out.exists():raise ValueError('neither representation certified')
    result=json.loads((out/'state.json').read_bytes())
    source=(out/'program.boy').read_bytes()
    if result['artifact']['source']!=sha(source):raise ValueError('source digest')
    (E/f'fresh-{name}.boy').write_bytes(source)
    row=dict(name=name,seed=seed,hand=build,attempts=attempts,product=result['artifact'],
             method=result['method'],blocks=result['blocks'],layout=result['layout'],batches=[])
    apps=dict(hand=hand,generated=out/'program')
    rng=random.Random(seed)
    warm=test_input(k,f,s,step,[sample(seed,11947,0)])
    for app in apps.values():run(app,path,*warm)
    for mode in range(3):
        order=list(apps)
        for j in range(8):
            if j%2==0:rng.shuffle(order)
            else:order.reverse()
            sizes=[rng.randrange(17000,24900),rng.randrange(33500,41800),rng.randrange(49000,60800),
                   rng.randrange(67600,81600),rng.randrange(90000,113000)]
            seeds=[rng.getrandbits(64) for _ in sizes]
            data,expected=test_input(k,f,s,step,[sample(a,n,mode) for a,n in zip(seeds,sizes)])
            if len(data)!=sum(sizes)+len(sizes):raise ValueError('length')
            times={x:run(apps[x],path,data,expected) for x in order}
            row['batches'].append(dict(mode=mode,sizes=sizes,seeds=seeds,order=order,
                                 stdin=sha(data),stdout=sha(expected),results=times))
    if len({b['stdin'] for b in row['batches']})!=24:raise ValueError('repeated sample')
    return row

def report(row):
    groups=row['batches']
    def ratios(unit):return [b['results']['hand'][unit]/b['results']['generated'][unit] for b in groups]
    def summary(unit):
        values=ratios(unit)
        split=[statistics.median(values[i:i+8]) for i in range(0,24,8)]
        return [*map(lambda x:round(x,4),split),round(statistics.geometric_mean(split),4),sum(z>1 for z in values)]
    def med(label,unit,scale=1):return round(statistics.median(b['results'][label][unit] for b in groups)/scale)
    print(row['name'],row['method'],'shared' if row['blocks']['used'] else 'single',
          'CPU',summary('cpu_us'),'wall',summary('wall_ns'),
          'CPU us',med('hand','cpu_us'),med('generated','cpu_us'),
          'wall us',med('hand','wall_ns',1e3),med('generated','wall_ns',1e3),
          'CLI ms',round(row['attempts'][-1]['cost']['wall_ns']/1e6),
          'RSS KiB',med('hand','rss_bytes',1024),med('generated','rss_bytes',1024),
          'bytes',row['product']['bytes'],flush=True)

def metadata():
    if fourth.manifest()!=json.loads(fourth.FROZEN.read_bytes()):raise ValueError('source change')
    return {str(p.relative_to(ROOT)):dig(p) for p in (SOURCE,CLI,fourth.FROZEN)}

if __name__=='__main__':
    if sys.argv[1]=='test':
        hashes=metadata()
        seed=int(sha(json.dumps(hashes,sort_keys=True).encode())[:16],16)
        results=dict(sources=hashes,platform=platform.platform(),cases={})
        for i,name in enumerate(NAMES):
            with tempfile.TemporaryDirectory(prefix='gb-fresh-') as folder:
                r=fresh(name,seed+i,Path(folder))
                results['cases'][name]=r
            report(r)
        if hashes!=metadata():raise ValueError('inputs changed')
        DATA.write_text(json.dumps(results,separators=(',',':'))+'\n')
    elif sys.argv[1]=='report':
        saved=json.loads(DATA.read_bytes())
        if saved['sources']!=metadata():raise ValueError('source mismatch')
        for r in saved['cases'].values():report(r)
