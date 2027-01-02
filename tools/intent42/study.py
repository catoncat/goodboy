"""Freeze language and compiler, then test an independently prepared application."""
from pathlib import Path
import json,sys,tempfile,random,subprocess,hashlib,time
from statistics import median
from compiler import ROOT,HERE,compile_intent,parse,blocks,sha,run
from discover import dig
FILES=('front.py','compiler.py','study.py','../goodboy-intent','../goodboy-discover',
       '../raw42/discover.py','../raw42/reinvent.py','../raw42/defer.py')

def reject():
    stream='stream logs(value: 0..3)\n'
    query='total = sum a.value for a,b in logs where a before b\n'
    examples=['stream logs(x: 0..64)\n'+query,
              stream+query.replace(' where a before b',''),
              stream+query.replace('a before b','a before a'),
              stream+query.replace('a.value','a.value // b.value'),
              stream+query.replace('a.value','a.value - b.value'),
              stream+query.replace('a.value','4294967295 * b.value'),
              stream+query.replace('a.value','read_line()'),
              stream+query.replace('a.value','b.ghost'),
              stream+query.replace('a.value','a.value == b.value'),
              stream+query.replace('a.value','65536'),
              stream+'let x = write(a.value)\n'+query,
              stream+'let x = 1\nlet x = 2\n'+query]
    for src in examples:
        try: parse(src).matrix()
        except ValueError: continue
        raise AssertionError('accepted '+src)
    spec=parse(stream+query.replace('a.value','a.value // b.value if b.value > 0 else 0'))
    assert spec.matrix()[3][0]==0
    for bad in [[0],{},dict(value=-1),dict(value=True),dict(value=5),dict(value=1,c=0)]:
        try: spec.encode(bad)
        except ValueError: continue
        raise AssertionError('bad record')
    return dict(static_errors=len(examples),bad_records=6,lazy_branch=True)

def oracle(rows,fee,running=False):
    out=[]
    for row in rows:
        counts={};total=0
        for x in row:
            total=(total+sum(n*fee(a,x) for a,n in counts.items()))&0xffffffff
            if running: out.append(str(total))
            counts[x]=counts.get(x,0)+1
        out.append('.' if running else str(total))
    return ('\n'.join(out)+'\n').encode()

def pack(rows): return b''.join(bytes(48+x for x in row)+b'\n' for row in rows)

def study(work,name,source,fee,events,old,seed):
    spec=parse(source)
    d=spec.size
    matrix=spec.matrix()
    assert all(matrix[a][b]==fee(a,b) for a in range(d) for b in range(d))
    assert all(spec.encode(spec.decode(x))==x for x in range(d))
    variants={'literal':('literal',None),'hist':('hist',None),'intent':('search',None)}
    if old: variants['old']=('search',old)
    report=dict(source=source,old=old,size=d,builds={},seed=seed)
    binaries={}
    for label,(how,prev) in variants.items():
        path=work/label
        path.mkdir()
        binaries[label],report['builds'][label]=compile_intent(source,path,how,prev)
    # Previously unseen distribution and lengths. Verify against the external
    # Python implementation, without using the language interpreter as oracle.
    rows=[events(seed+i,n,mode) for i,(n,mode) in enumerate(
          [(9113,2),(21889,1),(53377,2),(64007,1),(79691,2),(97153,1)])]
    small=[[],[0,0],[0,d-1],[d-1,0],*[events(seed+231+i,n,i%3) for i,n in enumerate((3,28,138,319,848))]]
    assert all(0<=x<d for row in rows+small for x in row)
    report['small']=blocks(work,binaries,(pack(small),oracle(small,fee)),4,seed)
    del binaries['literal']
    inp,want=pack(rows),oracle(rows,fee)
    report.update(input=sha(inp),expected=sha(want),runs=blocks(work,binaries,(inp,want),10,seed+1))
    # Same contributor, different observation contract. All prefix totals
    # must be emitted, so a final settlement is illegal.
    folder=work/'prefix';folder.mkdir()
    prefix,info=compile_intent(source.replace('total =','running =').replace('total=','running='),folder)
    assert 'defer' not in info['programs'] and 'direct' not in info['programs']
    report['prefix']=dict(choice=info['choice'],plans=list(info['programs']),wall=info['wall_s'],
                          check=run(prefix,work,pack(small),oracle(small,fee,True)))
    pair=next(((a,b) for a in range(d) for b in range(a+1,d) if fee(a,b)!=fee(b,a)),None)
    if pair:
        a,b=pair
        report['witness']=[a,b,fee(a,b),fee(b,a)]
    return report

def show(record):
    for name,r in record['apps'].items():
        print(name,'domain',r['size'],'chars',len(r['source']),len(r['old'] or ''),'counterexample',r.get('witness'))
        for k,b in r['builds'].items():
            app=b['programs'][b['choice']]
            line=[k,b['choice'],'build wall ms',round(b['wall_s']*1000),'bytes',app['bytes'],
                  'small CPU us',round(median(x['cpu_us'] for x in r['small'][k]))]
            if k in r['runs']:
                vals=r['runs'][k];base=r['runs']['hist']
                ratios=[a['cpu_us']/x['cpu_us'] for a,x in zip(base,vals)]
                line+=['CPU us',round(median(x['cpu_us'] for x in vals)),
                       'wall us',round(median(x['wall_ns'] for x in vals)/1e3),
                       'RSS KiB',round(median(x['rss_bytes'] for x in vals)/1024),
                       'vs hist',round(median(ratios),3),'wins',sum(t>1 for t in ratios)]
            print(*line)
        print('prefix',r['prefix']['plans'],'->',r['prefix']['choice'])
        if r['old']:
            def digest(k):
                b=r['builds'][k];return b['programs'][b['choice']]['binary']
            print('selected old and new binaries identical',digest('intent')==digest('old'))
    print(record['invalid'])

def entry(mode):
    docs={p:dig(HERE/p) for p in FILES}
    result=dict(files=docs,invalid=reject(),apps={})
    if mode=='freeze':
        from business import cases
        seed=100310
        entries=cases()
    else:
        path=Path(sys.argv[3])
        frozen=json.loads(path.read_text())
        assert frozen['files']==docs
        result['freeze']=dig(path)
        result['sealed']=dig(HERE/'sealed_case.py')
        seed=int(result['freeze'][:16],16)
        from sealed_case import case
        source,fee,events,result['note']=case()
        entries=[('sealed',source,fee,events,None)]
    for name,source,fee,events,old in entries:
        with tempfile.TemporaryDirectory(prefix='gb-intent-test-') as d:
            result['apps'][name]=study(Path(d),name,source,fee,events,old,seed)
        print(name,'passed',flush=True)
    return result

if __name__=='__main__':
    mode,path=sys.argv[1],Path(sys.argv[2])
    if mode=='report': show(json.loads(path.read_bytes()))
    else:
        assert mode in ('freeze','test')
        result=entry(mode)
        path.write_text(json.dumps(result,separators=(',',':'))+'\n')
        show(result)
