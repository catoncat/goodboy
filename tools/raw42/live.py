"""Observe a live producer and carry exact work into the permutation."""
import ctypes as C
from pathlib import Path
import tempfile, subprocess, json, sys, random
from statistics import geometric_mean,median
from lab import Batch, U, P, L, data, source_digest, HERE, ROOT
from forge import generate, SOURCES
from forge_app import run, report
NAMES=['watch','discard','restart','resume','replan']
FILES=SOURCES+['live.py','live.h','live.c','live_body.h','forge_app.py',
               '../../runtime/proven_rank.h']
TRACE=r"""
static unsigned call(const uint32_t *a,uint32_t n,uint32_t r,uint32_t *ids,
                     unsigned how,uint64_t *log,uint32_t *route) {
    memset(steps,0,sizeof(steps));
    GBWork s;
    if (n<256 || !gb_begin(&s,a,n,how)) {
        rc_order(a,n,ids,r,RC_ORDER_AUTO);
        memcpy(log,steps,sizeof(steps));
        return 0;
    }
    for (uint32_t j=64;j<n;j++) gb_accept(&s,a,j,a[j],how);
    gb_done(&s,a,n,ids,r,how);
    memcpy(log,steps,sizeof(steps));
    for (unsigned i=0;i<s.plan.count;i++) {
        route[2*i]=s.plan.lane[i].from; route[2*i+1]=s.plan.lane[i].mask;
    }
    return s.plan.count;
}
unsigned trace(const uint32_t *a,uint32_t n,uint32_t r,uint32_t *ids,
               unsigned how,uint64_t *log,uint32_t *route) {
    return call(a,n,r,ids,how,log,route);
}
"""

def build():
    header=(HERE/'forge.h').read_text()
    start=header.index('typedef struct')
    end=header.index('static GBRoute gb_route')
    abi=(HERE/'live.h').read_text().replace('@TYPES@',header[start:end])
    header=header[:start]+abi+header[end:]
    at=header.index('static int gb_scatter(')
    helper=header[at:header.rindex('#endif')]
    assert 'GBRoute p=gb_route(varied,mode>3);' in helper
    helper=helper.replace('gb_scatter(', 'gb_resume(').replace('unsigned mode) {',
        'unsigned mode,GBRoute p,uint32_t count[3][2048],unsigned ready) {')
    helper=helper.replace('    GBRoute p=gb_route(varied,mode>3);','').replace(
        '    uint32_t count[3][2048];','').replace('    for (unsigned i=0;i<passes;i++) memset',
        '    if (!ready) for (unsigned i=0;i<passes;i++) memset').replace('if (fused) {','if (fused && !ready) {')
    src=generate(6).replace('#include "forge.h"',header+'\n'+helper)+'\n'+(HERE/'live.c').read_text()
    proven=(ROOT/'runtime/proven_rank.h').read_text().replace('#define RC_PROVEN_BODY(', '#define GB_ORIGINAL_BODY(')
    anchor='#define RC_PROVEN_RANK_WITH('
    assert proven.count(anchor)==1
    def headers(how):
        return {'proven_rank.h':proven.replace(anchor,abi+'\n#define GB_HOW '+str(how)+'u\n'+
                             (HERE/'live_body.h').read_text()+'\n'+anchor)}
    return src,headers

def variants():
    src,headers=build()
    return {'auto':(None,),'coverCarry':(generate(6),),'carry':(generate(3),),
            **{label:(src,headers(i)) for i,label in enumerate(NAMES,1)}}

def development():
    # Prefixes share exactly the same low-cardinality representation. A late
    # key introduces a second range or fills a gap between earlier ranges.
    rng=random.Random(265024)
    for n in [911,13101,51031]:
        for j,(a,b) in enumerate([(0x001ffff8,0xfffffff8),(0x03ff0003,0xc000003f),
                                  (0xe00000ff,0x0ffff000),(0x0ff80000,0xf00000ff),
                                  (0x00ff00ff,0xff00ff00),(0xffffffff,0xffffffff)]):
            base=rng.getrandbits(32)
            keys=[base^(rng.getrandbits(32)&(a if i<3*n//4 else b)) for i in range(n)]
            yield 'late'+str(j),keys,j%2
    yield 'constant',[12]*2047,1
    yield 'descending',list(reversed(range(5061))),0
    yield 'small',[0,2,2,1],1
    yield 'narrow',[rng.randrange(16384) for _ in range(15003)],0

def check(work,batches):
    src,_=build()
    f=work/'trace.c'
    f.write_text('#define GB_TRACE 1\n'+src+TRACE)
    exe=work/'trace.so'
    subprocess.run(['cc','-std=c11','-O3','-Wall','-Werror','-I',ROOT/'runtime',
                    '-fPIC','-shared',f,'-o',exe],check=True)
    t=C.CDLL(str(exe)).trace
    t.argtypes=[P,U,U,P,U,C.POINTER(L),P]
    t.restype=U
    results=[]
    for tag,keys,rev in batches:
        b=Batch(tag,keys,rev)
        original=bytes(b.keys)
        row=dict(name=tag,n=b.n,rev=rev,trace={})
        for i,name in enumerate(NAMES,1):
            log=(L*8)();p=(U*6)()
            C.memset(b.out,255,b.n*4)
            m=t(b.keys,b.n,rev,b.out,i,log,p)
            if bytes(b.out)!=b.reference or bytes(b.keys)!=original:
                raise ValueError((name,b.name,'wrong keys or permutation'))
            row['trace'][name]=dict(counters=list(log),route=[[p[2*j],p[2*j+1].bit_length()] for j in range(m)])
        assert len(set(str(row['trace'][n]['route']) for n in NAMES[:4]))==1
        results.append(row)
    return results

def show(rows):
    print('verified',len(rows),'cases per strategy')
    for key in NAMES:
        items=[r['trace'][key]['counters'] for r in rows]
        print(key,'activated',sum(bool(a[0]) for a in items),'n',sum(r['n'] for r in rows if r['trace'][key]['counters'][0]),
              'head, head recount, changes, replay digits, inherited digits, final recount, lanes, fallback n',
              *map(sum,zip(*items)))

def train(work):
    from sealed import client
    seed=int(source_digest(ROOT/'evidence/v42/forge-freeze.json')[:16],16)
    rows=check(work,development())
    show(rows)
    record=run(work,client(seed),variants(),seed,10)
    report(record)
    return dict(trace=rows,app=record,source={x:source_digest(HERE/x) for x in FILES})

def unseen(work,freeze):
    src=json.loads(freeze.read_bytes())
    assert src['source']=={x:source_digest(HERE/x) for x in FILES}
    seed=int(source_digest(freeze)[:16],16)
    from unseen import cases,client
    rows=check(work,cases(seed))
    show(rows)
    record=run(work,client(seed),variants(),seed,12)
    report(record)
    return dict(trace=rows,app=record,freeze=source_digest(freeze),test=source_digest(HERE/'unseen.py'))

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='report':
        rec=json.loads(Path(sys.argv[2]).read_bytes())
        show(rec['trace']);report(rec['app'])
    else:
        assert mode in ['freeze','test']
        with tempfile.TemporaryDirectory(prefix='gb-live-') as d:
            record=train(Path(d)) if mode=='freeze' else unseen(Path(d),Path(sys.argv[3]))
        Path(sys.argv[2]).write_text(json.dumps(record,indent=1)+'\n')
