"""Execute the unmodified Goodboy ordering algorithms with an optional selector."""
import ctypes as C
from array import array
from hashlib import sha256
import json
import math
from pathlib import Path
from random import Random
from statistics import median,geometric_mean
import subprocess
import tempfile
import time

U,L=C.c_uint32,C.c_uint64
P=C.POINTER(U)
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
MASK=(1<<32)-1
ACTIONS=[(2,6),(1,6),(1,2)]  # count / 11 bits, 8 / 11 bits, 8 bits / count

def source_digest(path):
    return sha256(path.read_bytes()).hexdigest()


class Batch:
    def __init__(self,tag,keys,rev):
        n=len(keys)
        self.name=tag
        self.n=n
        self.rev=rev
        self.w=max(keys)-min(keys)+1
        self.varied=0
        for x in keys:
            self.varied |= x ^ keys[0]
        self.buf=array('I',keys)
        assert self.buf.itemsize==4
        self.keys=(U*n).from_buffer(self.buf)
        self.out=(U*n)()
        self.reference=array('I',sorted(reversed(range(n)) if rev else range(n),
                                        key=keys.__getitem__)).tobytes()

class Lab:
    def __init__(self,dir):
        path=dir/'probe.so'
        t=time.process_time()
        before=time.monotonic()
        subprocess.run(['cc','-shared','-fPIC','-std=c11','-Wall','-Wextra','-Werror',
                        '-O3','-I',ROOT/'runtime',HERE/'probe.c','-o',path],check=True)
        self.compile=dict(wall_s=time.monotonic()-before,bytes=path.stat().st_size)
        lib=C.CDLL(str(path))
        self.probe=lib.probe
        self.probe.argtypes=[P,U,P,U,U,U,U,U,P,L,U,U]
        self.probe.restype=L
        self.score=lib.score
        self.score.argtypes=[P,U,L,U,U,P]
        self.score.restype=L

    def measure(self,task,batches,agents,rounds,rng):
        rows={name:[] for name in agents}
        actions=ACTIONS[task]
        for b in batches:
            runs={name:[] for name in agents}
            if 2 in actions:
                assert b.w<=262144 and (b.w<=256 or b.w<=8*b.n), (b.name,b.n,b.w)
            order=list(agents)
            for it in range(rounds+1):
                if it<=1 or it%2: rng.shuffle(order)
                else: order.reverse()
                for name in order:
                    agent=agents[name]
                    fixed=agent.get('fixed',0)
                    code=(U*56)(*agent.get('code',[]))
                    reps=max(1,56000//b.n)
                    elapsed=self.probe(b.keys,b.n,b.out,b.rev,fixed,agent.get('kind',0),
                                       *actions,code,agent.get('cut',0),agent.get('flip',0),reps)
                    if bytes(b.out)!=b.reference: raise ValueError((name,b.name,'wrong permutation'))
                    if it:runs[name].append(elapsed/reps)
            for name in runs: rows[name].append(runs[name])
        return dict(cases=[[b.name,b.n,b.w,b.rev] for b in batches],ns=rows)

    def observe(self,batches,kind,code):
        c=(U*56)(*code)
        return [int(self.score(b.keys,b.n,b.w,b.varied,kind,c)) for b in batches]


def data(task,seed):
    r=Random(seed)
    if task==0:
        for n,w in [(24576,156937),(36637,201037),(45811,99367),(58471,254019),
                    (65531,175093),(81617,228391)]:
            base=sorted([0,w-1]+[r.randrange(w) for _ in range(n-2)])
            offset=r.choice([0,0x801,0xc0000000])
            for kind in ('shuffled','near','local','blocks','dup','half','few'):
                a=base.copy()
                if kind=='shuffled': r.shuffle(a)
                elif kind=='near':
                    for _ in range(n//256):
                        i,j=r.randrange(n),r.randrange(n)
                        a[i],a[j]=a[j],a[i]
                elif kind=='local':
                    for i in range(0,n,113):
                        part=a[i:i+113];r.shuffle(part);a[i:i+113]=part
                elif kind=='blocks':
                    chunks=[a[i:i+511] for i in range(0,n,511)]
                    r.shuffle(chunks);a=sum(chunks,[])
                elif kind=='dup':
                    pool=r.sample(a,23);a=[0,w-1]+r.choices(pool,k=n-2)
                elif kind=='half':
                    m=n//2; prefix=a[:m];r.shuffle(prefix);a[:m]=prefix
                else:
                    pool=[0,w-1]+r.sample(a,780)
                    a=pool+r.choices(pool,k=n-len(pool))
                yield kind,[x+offset for x in a],r.randrange(2)
    else:
        for n in [6043,11789,19001,29879,55021,84121]:
            for i,(bits,shift) in enumerate([(16,0),(18,0),(18,8),(20,3),
                                              (23,0),(24,8),(28,2),(32,0)]):
                mask=(1<<bits)-1
                prefix=r.getrandbits(32) & ~(mask<<shift)
                a=[prefix|(r.getrandbits(bits)<<shift) for _ in range(n)]
                if i==5:
                    a.sort();a[1],a[n-3]=a[n-3],a[1]
                yield f'bits{bits}-{shift}',a,r.randrange(2)


def controls(task):
    a,b=ACTIONS[task]
    return dict(auto={},left={'fixed':a},right={'fixed':b})


def draw(r,kind):
    m=r.choice([12,16,24,32,48,64,96])
    c=[m,r.getrandbits(32),r.choice([2**32//m,r.getrandbits(32)]),
       r.choice([1,2,4,8,15,31,67,256,1024,19187])]
    if kind==1: return c+[r.randrange(12)]
    length=r.randint(1,5)
    c += [r.choice([r.randrange(1,32),r.getrandbits(32)]),length,0,r.randrange(4)]
    for j in range(length):
        i=r.choice([0,1] if j==0 else [0,1,7+j])
        k=r.choice([0,1,2,3,4,r.randrange(8+j)])
        c.append(r.randrange(16)|(i<<8)|(k<<16))
    return c


def fit(values,penalties):
    # Optimal single cut in both directions. Evaluate equal observations together.
    order=sorted(range(len(values)),key=values.__getitem__)
    total=sum(penalties)
    current=0.0
    best=(0.,max(values),0)
    for j,i in enumerate(order):
        current+=penalties[i]
        if j+1<len(order) and values[order[j+1]]==values[i]: continue
        best=min(best,(current,values[i],1),(total-current,values[i],0))
    return best


def losses(t):
    return [math.log(median(b)/median(a)) for a,b in zip(t['ns']['left'],t['ns']['right'],strict=True)]


def search(lab,batches,t,kind,seed,budget):
    rng=Random(seed)
    penalties=losses(t)
    log=[]
    start=time.process_time()
    for trial in range(budget):
        c=draw(rng,kind)
        vals=lab.observe(batches,kind,c)
        cost,cut,flip=fit(vals,penalties)
        log.append(dict(code=c,cut=cut,flip=flip,kind=kind,
                        loss=cost/len(vals),right=[i for i,x in enumerate(vals) if (x>cut)^flip]))
    return dict(winner=min(log,key=lambda row:row['loss']),trials=log,cpu=time.process_time()-start)


def ratios(data,reference='auto'):
    for key,rows in data['ns'].items():
        ratios=[median(a)/median(b) for a,b in zip(data['ns'][reference],rows,strict=True)]
        print(key,round(geometric_mean(ratios),3),sum(x>1 for x in ratios),'/',len(rows))


def initial(dst):
    with tempfile.TemporaryDirectory(prefix='raw42-') as d:
        lab=Lab(Path(d))
        record=dict(compile=lab.compile,results=[])
        for task in (0,1):
            batches=[Batch(*b) for b in data(task,31007+task)]
            t=lab.measure(task,batches,controls(task),5,Random(9221+task))
            print('task',task,len(batches),'left faster',sum(x>0 for x in losses(t)),flush=True)
            results={'train':t}
            for kind,label in [(1,'named'),(2,'raw')]:
                r=search(lab,batches,t,kind,33109+task,192)
                results[label]=r
                w=r['winner'];print(label,round(math.exp(-w['loss']),3),w['code'],flush=True)
            record['results'].append(results)
            dst.write_text(json.dumps(record,separators=(',',':'))+'\n')


if __name__=='__main__':
    import sys
    initial(Path(sys.argv[1]))
