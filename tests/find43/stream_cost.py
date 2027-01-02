"""Replay all three second-round stream applications. Includes I/O, startup, and undo."""
from study import GB,INPUT,command
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from tempfile import TemporaryDirectory
import hashlib,json,runpy,sys
base=INPUT/'freshstream'
cases=runpy.run_path(str(base/'test.py'))
report={}
with TemporaryDirectory() as tmp:
    for rate,mod in cases['CASES']:
        key=rate.__name__
        src=base/(key+'.boy')
        data,lines=cases['oracle'](rate,mod)
        data=data.encode()*8
        expect=('\n'.join(lines)+'\n').encode()*8
        stats={'reads':8*len(lines),'expected_sha256':hashlib.sha256(expect).hexdigest()}
        report[key]=stats
        modes=('basic','default')
        for mode in modes:
            app=Path(tmp)/mode
            t=perf_counter_ns()
            r=command([GB,'release',app,'--explain',*(['--discovery=basic'] if mode=='basic' else []),src])
            stats[mode]={'compile_ms':(perf_counter_ns()-t)/1e6,'bytes':app.stat().st_size,
                         'last':r.stderr.decode().strip().splitlines()[-1].strip(),'ms':[]}
        ratios=[]
        for i in range(-1,6):
            for mode in modes[::(1 if i%2 else -1)]:
                t=perf_counter_ns()
                got=command([Path(tmp)/mode],input=data).stdout
                ms=(perf_counter_ns()-t)/1e6
                assert got==expect,(key,mode,i)
                if i>=0:stats[mode]['ms'].append(ms)
            if i>=0:ratios.append(stats['basic']['ms'][-1]/stats['default']['ms'][-1])
        for mode in modes:stats[mode]['median_ms']=median(stats[mode]['ms'])
        stats['paired_speedup']=median(ratios)
        print(key,stats['basic']['last'],stats['default']['last'],round(median(ratios),3),flush=True)
Path(sys.argv[1]).write_text(json.dumps(report,indent=2)+'\n')
