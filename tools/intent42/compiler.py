"""Translate typed intentions into verified offline Goodboy candidates."""
import sys,json,time,runpy,random,tempfile,subprocess,os
from statistics import median
from pathlib import Path
from front import parse,require
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'tools/raw42'))
from discover import CC,application,invoke,sha,run,blocks,controls,mainbody,synthesize,emit
import reinvent
discovery=runpy.run_path(str(ROOT/'tools/goodboy-discover'))

def builders(spec,pair,m,seed,log,how):
    if len(spec.binders)==1:
        yield 'map',pair+mainbody('','','paid = paid + charge(x,0u);')
    elif how=='literal':
        yield 'literal',controls(pair)['pairs']
    elif how=='hist':
        yield 'hist',controls(pair)['hist']
    elif spec.mode=='total':
        yield from discovery['consider'](m,pair,seed,log)
    else:
        # The output trace must be valid after every occurrence. A terminal
        # settlement would make this observable prefix incomplete.
        yield 'hist',controls(pair)['hist']
        if any(any(row) for row in m):
            for name,fn,lower in [('scalar',synthesize,lambda w:emit(w['steps'])),
                                  ('sparse',reinvent.search,reinvent.emit)]:
                rec=log[name]=fn(m,seed,True)
                if rec['best']: yield name,lower(rec['best'][0])

def lower(text,spec):
    text=text.replace('if x >= 64u',f'if x >= {spec.size}u')
    if spec.mode=='running':
        before='        }\n        print(show(paid));'
        require(text.count(before)==1,'selected candidate cannot expose prefixes')
        text=text.replace(before,'            print(show(paid));\n        }\n        print(".");')
    return text

def batch(spec,m,rows):
    data=[];expected=[]
    for row in rows:
        data.append(bytes(x+48 for x in row)+b'\n')
        total=0;counts=[0]*spec.size
        for x in row:
            if len(spec.binders)==1: total+=m[x][0]
            else: total+=sum(c*m[a][x] for a,c in enumerate(counts))
            total&=0xffffffff
            counts[x]+=1
            if spec.mode=='running': expected.append(str(total))
        expected.append('.' if spec.mode=='running' else str(total))
    return b''.join(data),('\n'.join(expected)+'\n').encode()

def compile_intent(source,work,how='search',old=None):
    wall=time.monotonic()
    start=time.process_time()
    spec=parse(source)
    m=spec.matrix()
    pair=old if old else spec.goodboy()
    proof=dict(source=source,fields=spec.fields,states=spec.size,binders=spec.binders,mode=spec.mode,
               how=how,old=bool(old),lowered=pair,programs={},search={})
    proof['frontend_s']=time.process_time()-start
    driver=pair+'\nfn main() { each a in 64u { each b in 64u { print(show(charge(a,b))); } } }'
    exe,proof['extract']=application(work,'extract',driver)
    _,dump=invoke([exe],b'',work)
    require(list(map(int,dump.splitlines()))==[v for row in m for v in row],'lowering disagrees with source')
    seed=int(sha(dump)[:16],16)
    d=spec.size
    cases=[[],*[[x] for x in range(d)],*[[a,b] for a in range(d) for b in range(d)]]
    rng=random.Random(seed)
    cases.extend([[rng.randrange(d) for _ in range(n)] for n in (3,29,71,319)])
    test=batch(spec,m,cases)
    apps={}
    for key,text in builders(spec,pair,m,seed,proof['search'],how):
        exe,info=application(work,key,lower(text,spec))
        run(exe,work,*test)
        proof['programs'][key]=info
        apps[key]=exe
    choice=next(iter(apps))
    if len(apps)>1:
        inputs=batch(spec,m,[[rng.randrange(d) for _ in range(n)] for n in (19501,27371,36557)])
        scores=proof['calibration']=blocks(work,apps,inputs,6,seed)
        choice=min(scores,key=lambda label:median(x['cpu_us'] for x in scores[label]))
    proof.update(choice=choice,cases=len(cases),wall_s=time.monotonic()-wall,driver_cpu_s=time.process_time()-start)
    return apps[choice],proof

def build_file(src,folder,how):
    require(not folder.exists(),'output directory already exists')
    with tempfile.TemporaryDirectory(prefix='gb-intent-') as tmp:
        exe,report=compile_intent(src.read_text(),Path(tmp),how)
        folder.mkdir()
        (folder/'source.intent').write_text(report['source'])
        (folder/'program.boy').write_text(report['programs'][report['choice']]['text'])
        (folder/'proof.json').write_text(json.dumps(report,indent=1)+'\n')
        import shutil
        shutil.copy2(exe,folder/'program')
        print(report['states'],'records,',report['cases'],'checks, plans',list(report['programs']),
              'selected',report['choice'],'build seconds',round(report['wall_s'],3))

def execute(folder):
    spec=parse((folder/'source.intent').read_text())
    for line in sys.stdin:
        row=json.loads(line)
        require(isinstance(row,list),'expected an array of records per line')
        data=bytes(48+spec.encode(x) for x in row)+b'\n'
        out=subprocess.check_output([(folder/'program').resolve()],input=data).splitlines()
        if spec.mode=='total':
            require(len(out)==1,'invalid result')
            print(int(out[0]),flush=True)
        else:
            require(out[-1:]==[b'.'] and len(out)==len(row)+1,'invalid result')
            print(json.dumps([int(x) for x in out[:-1]]),flush=True)
