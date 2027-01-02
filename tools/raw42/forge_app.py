"""Use real release builds and swap only an experimental runtime in private kits."""
import sys, json, random, subprocess, tempfile, platform
from pathlib import Path
from statistics import median
from hashlib import sha256
from forge import MODES,generate,HERE,ROOT,source_digest
sys.path.insert(1,str(ROOT/'tools'))
from mag42.compare import invoke

RELEASE=ROOT/'build'

def kit(dir,label,code,head=None):
    if code is None: return RELEASE,{}
    path=dir/('kit-'+label)
    lib=path/'lib'
    lib.mkdir(parents=True)
    for item in ('goodboy','goodboy-cc'):
        (path/item).symlink_to(RELEASE/item)
    if head is None: (path/'include').symlink_to(RELEASE/'include')
    else:
        import shutil
        shutil.copytree(RELEASE/'include',path/'include')
        for f,s in head.items(): (path/'include'/f).write_text(s)
    for file in (RELEASE/'lib').glob('*.o'):
        if file.name!='order.o': (lib/file.name).symlink_to(file)
    src=path/'order.c'
    src.write_text(code)
    compile,_=invoke(['cc','-std=c11','-O3','-Werror','-I',HERE,'-I',ROOT/'runtime',
                     '-c',src,'-o',lib/'order.o'],b'',dir)
    return path,dict(source=source_digest(src),objbytes=(lib/'order.o').stat().st_size,compile=compile)


def run(work,client,variants,seed,rounds=12):
    name,source,stdin,want,count=client
    src=work/(name+'.boy')
    src.write_text(source)
    emitted=subprocess.check_output([RELEASE/'goodboy','emit',src])
    assert b'RC_PROVEN_RANK_WITH(' in emitted
    order=list(variants)
    rng=random.Random(seed)
    rng.shuffle(order)
    result=dict(name=name,source=source_digest(src),seed=seed,rounds=rounds,count=count,
                stdin=sha256(stdin).hexdigest(),answer=sha256(want).hexdigest(),platform=platform.platform(),
                emitted=sha256(emitted).hexdigest(),variants={},orders=[])
    apps={}
    def verified(label):
        metrics,got=invoke([apps[label]],stdin,work)
        if got!=want: raise ValueError((label,'answer mismatch'))
        return metrics
    for label in order:
        path,extra=kit(work,label,*variants[label])
        app=apps[label]=work/(name+'-'+label)
        build,_=invoke([path/'goodboy','release',app,src],b'',work)
        result['variants'][label]=dict(build=build,object=extra,bytes=app.stat().st_size,
                   binary=source_digest(app),warmup=verified(label),runs=[])
    for i in range(rounds):
        if not i%2: rng.shuffle(order)
        else: order.reverse()
        result['orders'].append(order[:])
        for label in order: result['variants'][label]['runs'].append(verified(label))
    return result

def report(t):
    print(t['name'],t['count'],'requests per process,',t['rounds'],'paired blocks,',t['platform'])
    stats=t['variants']
    print('program     CPU_us  wall_us  RSS_KiB  bytes buildCPU_us  buildwall_us  objCPU_us  vs_auto  wall_ratio wins')
    for label,v in stats.items():
        runs=v['runs']
        def mid(key): return median(x[key] for x in runs)
        def speed(key): return [a[key]/b[key] for a,b in zip(stats['auto']['runs'],runs,strict=True)]
        ratio=speed('cpu_us')
        print(f"{label:11} {mid('cpu_us'):6.0f} {mid('wall_ns')/1e3:8.0f} {mid('rss_bytes')/1024:8.0f}",
              f"{v['bytes']:7} {v['build']['cpu_us']:10} {v['build']['wall_ns']/1e3:12.0f}",
              f"{v['object'].get('compile',{}).get('cpu_us','-'):>10} {median(ratio):8.3f}",
              f"{median(speed('wall_ns')):10.3f} {sum(x>1 for x in ratio)}/{len(ratio)}")


if __name__=='__main__':
    if sys.argv[1]=='report':
        report(json.loads(Path(sys.argv[2]).read_bytes()))
    else:
        from sealed import client
        frozen=Path(sys.argv[1])
        meta=json.loads(frozen.read_bytes())
        for name,digest in meta['source'].items(): assert source_digest(HERE/name)==digest
        seed=int(source_digest(frozen)[:16],16)
        with tempfile.TemporaryDirectory(prefix='gb-forge-app-') as d:
            data=run(Path(d),client(seed),{name:(generate(i) if i else None,) for i,name in enumerate(MODES)},seed)
        data.update(holdout=source_digest(HERE/'sealed.py'),freeze=source_digest(frozen))
        Path(sys.argv[2]).write_text(json.dumps(data,indent=1)+'\n')
        report(data)
