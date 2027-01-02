"""Synthesize actual scatter routes, not labels. All builds stay under a temporary directory."""
from pathlib import Path
import ctypes as C, tempfile, subprocess, json, random, sys, time, platform, resource
from statistics import median,geometric_mean
from lab import Lab,Batch,HERE,ROOT,data,U,P,L,source_digest,ratios

MODES=['auto','fixed','joint','carry','cover','coverJoint','coverCarry']
SOURCES=['forge.py','forge.h','lab.py','../../runtime/order.c','../../runtime/order.h']
WRAPPER=r"""
#include <time.h>
static volatile uint32_t sink;
static uint64_t ticks(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)) abort();
    return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;
}
uint64_t probe(const uint32_t *k,uint32_t n,uint32_t *p,uint32_t rev,uint32_t fixed,
               uint32_t kind,uint32_t first,uint32_t second,const uint32_t *c,
               uint64_t cut,uint32_t inv,unsigned reps) {
    mode=fixed;
    uint64_t start=ticks();
    for (unsigned i=0;i<reps;i++) {
        rc_order(k,n,p,rev,RC_ORDER_AUTO);
        if (n) sink+=p[i%n];
    }
    return ticks()-start;
}
unsigned show(uint32_t varied,uint32_t *out) {
    GBRoute p=gb_route(varied,1);
    if (!varied) return 0;
    if (!gb_valid(p,varied)) abort();
    for (unsigned i=0;i<p.count;i++) { out[i*2]=p.lane[i].from; out[i*2+1]=p.lane[i].mask; }
    return p.count;
}
"""

def generate(mode=None):
    s=(ROOT/'runtime/order.c').read_text()
    mark='static void radix('
    body='    uint32_t mask = (1u << bits) - 1;'
    assert s.count(mark)==s.count(body)==1
    prefix='#define _POSIX_C_SOURCE 200809L\n'
    variable='static unsigned mode;' if mode==None else f'static const unsigned mode={mode}u;'
    s=s.replace(mark,'#include "forge.h"\n'+variable+'\n'+mark)
    s=s.replace(body,'    if (mode && gb_scatter(keys,n,ids,reverse,varied,mode)) return;\n'+body)
    return prefix+s+(WRAPPER if mode==None else '')


class Forge(Lab):
    def __init__(self,d):
        module=d/'forge.c'
        module.write_text(generate())
        path=d/'probe.so'
        start=time.monotonic()
        subprocess.run(['cc','-O3','-std=c11','-Wall','-Werror','-I',ROOT/'runtime',
                        '-I',HERE,'-fPIC','-shared',module,'-o',path],check=True)
        self.compile=dict(wall_s=time.monotonic()-start,bytes=path.stat().st_size)
        lib=C.CDLL(str(path))
        self.probe=lib.probe
        self.probe.argtypes=[P,U,P,U,U,U,U,U,P,L,U,U]
        self.probe.restype=L
        self.show=lib.show
        self.show.argtypes=[U,P]
        self.show.restype=U

    def route(self,b):
        out=(U*6)()
        n=self.show(b.varied,out)
        return [[out[2*i],out[2*i+1].bit_length()] for i in range(n)]


def checks(lab):
    r=random.Random(720147)
    shapes=set()
    for varied in list(range(1<<13))+[r.getrandbits(32) for _ in range(8192)]:
        out=(U*6)()
        n=lab.show(varied,out)
        mask=0
        for j in range(n):
            sub=out[2*j+1]<<out[2*j]
            assert not mask&sub and sub.bit_length()<=32
            mask|=sub
        assert mask&varied==varied
        shapes.add(tuple(out))
    for i in range(256):
        n=r.choice([0,1,2,3,31,128,129,1583,r.randrange(5,4096)])
        mask=r.getrandbits(32)
        keys=[r.getrandbits(32)&mask for _ in range(n)]
        if i%11==0: keys.sort(reverse=bool(i%2))
        if i%17==0: keys=[r.randrange(7)]*n
        if not n:
            for m in range(7): lab.probe(None,0,None,0,m,0,0,0,None,0,0,1)
        else:
            batch=[Batch(str(i),keys,i%2)]
            lab.measure(1,batch,agents(),1,r)
    return dict(masks=16384,shapes=len(shapes),arrays=256)

def agents(): return {name:{'fixed':i} for i,name in enumerate(MODES)}

def measure(lab,batches,seed,rounds):
    rec=lab.measure(1,batches,agents(),rounds,random.Random(seed))
    rec['routes']=[(b.varied,lab.route(b)) for b in batches]
    return rec

def scores(t):
    return {k:geometric_mean(median(a)/median(b) for a,b in zip(t['ns']['auto'],vals,strict=True))
            for k,vals in t['ns'].items()}

def run(mode,d,inputfile=None):
    lab=Forge(d)
    meta=dict(build=lab.compile,source={name:source_digest(HERE/name) for name in SOURCES},
              platform=platform.platform())
    if mode=='freeze':
        meta['checked']=checks(lab)
        print(meta['checked'],flush=True)
        batches=[Batch(*a) for a in data(1,31008)]
        t=measure(lab,batches,990391,7)
        # Freeze one choice before seeing the independent clients or inputs.
        score=scores(t)
        meta['choice']=max(score,key=score.get)
    else:
        rec=json.loads(inputfile.read_bytes())
        assert rec['source']==meta['source']
        meta.update(freeze=source_digest(inputfile),choice=rec['choice'],
                    holdout=source_digest(HERE/'sealed.py'))
        seed=int(meta['freeze'][:16],16)
        from sealed import cases
        batches=[Batch(*a) for a in cases(seed)]
        t=measure(lab,batches,seed,11)
    ratios(t)
    print('frozen selection',meta['choice'])
    meta['measurement']=t
    meta['peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    return meta

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='report':
        for path in sys.argv[2:]:
            rec=json.loads(Path(path).read_bytes())
            print(path,rec['choice']);ratios(rec['measurement'])
    else:
        assert mode in ['freeze','test']
        with tempfile.TemporaryDirectory(prefix='gb-cover-') as d:
            rec=run(mode,Path(d),Path(sys.argv[3]) if mode=='test' else None)
            Path(sys.argv[2]).write_text(json.dumps(rec,separators=(',',':'))+'\n')
