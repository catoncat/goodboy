"""Offline synthesis for ordered event pairs on a finite alphabet.

No prompt, service, hidden model parameters or evaluation labels enter search.
The only semantic input is a pure Goodboy two-argument function. Search sees
its complete one-pair response, never the answers for an event stream.
"""
import json,random,sys,time,subprocess,tempfile,importlib,platform,math
from pathlib import Path
from hashlib import sha256
from statistics import median
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
sys.path.insert(1,str(ROOT/'tools'))
from mag42.compare import invoke
CC=ROOT/'build/goodboy'
MASK=(1<<32)-1
BUDGET=144
LIMIT=16

def sha(data): return sha256(data).hexdigest()
def dig(p): return sha(p.read_bytes())
def word(n): return ((n+2**31)&MASK)-2**31
def literal(n): return str(n&MASK)+'u'
def flat(m): return (x for row in m for x in row)
def transpose(m): return list(zip(*m))

# A column with nonzero error witnesses an unfinished program. Use integer
# row operations to construct a direction spanning that column exactly. No
# division enters the generated code, including when every entry is even.
def direction(m,j,rng,contrast):
    indices=[i for i,row in enumerate(m) if row[j]]
    rng.shuffle(indices)
    rows=[m[i] for i in indices]
    if contrast:
        order=sorted(indices,key=lambda i:m[i][j])
        for a,b in zip(order,order[1:]):
            if m[a][j]!=m[b][j]:
                rows.append(tuple(x-y for x,y in zip(m[b],m[a])))
    rows.sort(key=lambda row:abs(row[j]))
    base=rows[0]
    for other in rows[1:]:
        if abs(base[j])==1: break
        if other[j]%base[j]==0: continue
        a,b=other,base
        while b[j]:
            q=a[j]//b[j]
            a,b=b,tuple(x-q*y for x,y in zip(a,b))
        base=a
    g=base[j]
    u=tuple(row[j]//g for row in m)
    v=tuple(map(word,base))
    assert all(word(row[j]-a*v[j])==0 for row,a in zip(m,u))
    return u,v

def difference(m,u,v):
    return [tuple(word(x-a*b) for x,b in zip(row,v)) for a,row in zip(u,m)]

def zeros(m): return not any(flat(m))

# Synthesize a cheap expression from a discovered vector. Collapse consecutive
# doubling bit coefficients into one field. Otherwise emit a finite projection.
def expression(v):
    v=tuple(map(word,v))
    weights=[word(v[1<<i]-v[0]) for i in range(6)]
    if any(word(v[0]+sum(weights[i] for i in range(6) if x&(1<<i)))!=v[x] for x in range(64)):
        return None,4
    s=[literal(v[0])] if v[0] else []
    i=0
    while i<6:
        if not weights[i]: i+=1;continue
        start=i
        i+=1
        while i<6 and weights[i]==word(weights[i-1]*2): i+=1
        e='x' if not start else '(x >> '+literal(start)+')'
        if i<6: e='('+e+' & '+literal((1<<(i-start))-1)+')'
        if weights[start]!=1: e='('+literal(weights[start])+' * '+e+')'
        s.append(e)
    if len(s)>3: return None,4
    return '('+' + '.join(s or ['0u'])+')',0 if not any(weights) else len(s)

def cost(steps):
    seen=set(); c=len(steps)*3
    for u,v in steps:
        for a in (u,v):
            if a not in seen: seen.add(a);c+=expression(a)[1]
    return c

def complexity(m):
    # Count unresolved equivalence classes in both directions. Coefficient
    # growth and unsatisfied equations break ties between equally small covers.
    count=sum(x!=0 for x in flat(m))
    return (len(set(m))+len(set(transpose(m))),max(abs(x) for x in flat(m)).bit_length(),count)

def synthesize(matrix,seed,guided):
    rng=random.Random(seed)
    begin=time.process_time()
    found={}
    attempts=[]
    first=None
    while len(attempts)<BUDGET:
        residual=matrix
        steps=[]
        while not zeros(residual) and len(steps)<LIMIT and len(attempts)<BUDGET:
            moves=[]
            t=transpose(residual)
            for q in range(min(5 if guided else 1,BUDGET-len(attempts))):
                rev=rng.getrandbits(1)
                rows,cols=(t,residual) if rev else (residual,t)
                available=[i for i,col in enumerate(cols) if any(col)]
                if guided and q<2:
                    # Attack the worst remaining witness, then its sparsest peer.
                    rng.shuffle(available)
                    if q==0: j=max(available,key=lambda i:sum(abs(x) for x in cols[i]))
                    else: j=min(available,key=lambda i:sum(bool(x) for x in cols[i]))
                else: j=rng.choice(available)
                a,b=direction(rows,j,rng,guided and q!=2)
                u,v=(b,a) if rev else (a,b)
                rem=difference(residual,u,v)
                sig=complexity(rem)
                c=cost([(u,v)])
                key=(sig[0],sig[1]+c*.20,sig[2],c)
                attempts.append(dict(step=len(steps),transpose=rev,witness=j,
                             unsolved=sig,work=c,used=False,direction=sha(str((u,v)).encode())[:16]))
                moves.append((key,len(attempts)-1,u,v,rem))
            _,i,u,v,residual=min(moves)
            attempts[i]['used']=True
            steps.append((u,v))
        if zeros(residual):
            assert all(word(sum(u[a]*v[b] for u,v in steps)-matrix[a][b])==0
                       for a in range(64) for b in range(64))
            key=sha(str(steps).encode())
            found[key]=steps
            if first==None: first=len(attempts)
            if not steps: break
    best=sorted(found.values(),key=lambda s:(cost(s),len(s)))[:2]
    return dict(attempts=attempts,first=first,solutions=len(found),cpu_s=time.process_time()-begin,
                best=[dict(cost=cost(s),width=len(s),steps=s) for s in best])


def mainbody(init,state,step):
    return f"""
fn main() {{
    {init}
    while true {{
        let line = read_line();
        if eof() {{ break; }}
        var paid = 0u;
        {state}
        each j in len(line) {{
            let x = line[j] - 48u;
            if x >= 64u {{ panic("event outside alphabet"); }}
            {step}
        }}
        print(show(paid));
    }}
}}
"""

def emit(steps):
    arrays={};init=[];state=[];take=[];put=[]
    def exp(v):
        formula,_=expression(v)
        if formula!=None: return formula
        if v not in arrays:
            var='p'+str(len(arrays))
            arrays[v]=var
            init.append('let '+var+' = new u32[64u];')
            for i,x in enumerate(v):
                if x: init.append(f'{var}[{i}u] = {literal(x)};')
        return arrays[v]+'[x]'
    for i,(u,v) in enumerate(steps):
        if all(x==1 for x in u): name='j'
        else:
            name='s'+str(i)
            state.append(f'var {name} = 0u;')
            put.append(f'{name} = {name} + {exp(u)};')
        take.append(name if all(x==1 for x in v) else name+' * '+exp(v))
    update='paid = paid + '+' + '.join(take or ['0u'])+';'
    return mainbody('\n    '.join(init),'\n        '.join(state),'\n            '.join([update]+put))

def controls(pair):
    literal=pair+mainbody('','','each i in j { paid = paid + charge(line[i] - 48u, x); }')
    histogram=pair+mainbody('''let kernel = new u32[4096u];
    each b in 64u { each a in 64u { kernel[b * 64u + a] = charge(a,b); } }''',
                            'let hist = new u32[64u];',
                            '''each i in 64u { paid = paid + hist[i] * kernel[x * 64u + i]; }
            hist[x] = hist[x] + 1u;''')
    return dict(pairs=literal,hist=histogram)

def application(work,label,source):
    src=work/(label+'.boy')
    src.write_text(source)
    app=work/label
    build,_=invoke([CC,'release',app,src],b'',work)
    return app,dict(build=build,bytes=app.stat().st_size,source=dig(src),binary=dig(app),text=source)

def run(app,work,inp,expected):
    metrics,got=invoke([app],inp,work)
    if got!=expected: raise ValueError((app.name,got[:120],expected[:120]))
    return metrics

def blocks(work,apps,sample,rounds,seed):
    order=list(apps)
    rng=random.Random(seed)
    result={k:[] for k in order}
    for k in order: run(apps[k],work,*sample)
    for i in range(rounds):
        if i%2==0: rng.shuffle(order)
        else: order.reverse()
        for k in order: result[k].append(run(apps[k],work,*sample))
    return result

def compute_oracle(ref):
    mat=[tuple(ref(a,b) for b in range(64)) for a in range(64)]
    assert all(0<=x<=65535 for x in flat(mat))
    return mat

def requests(oracle,events,seed,plan,slow=False):
    lines=[];answers=[]
    col=transpose(oracle)
    for i,(n,mode) in enumerate(plan):
        arr=events(seed+i,n,mode)
        assert len(arr)==n and all(0<=x<64 for x in arr)
        lines.append(bytes(48+x for x in arr)+b'\n')
        count=[0]*64
        total=0
        for b in arr:
            total+=sum(map(int.__mul__,count,col[b]))
            count[b]+=1
        if slow: assert total==sum(oracle[arr[i]][arr[j]] for j in range(n) for i in range(j))
        answers.append(str(total&MASK)+'\n')
    return b''.join(lines),''.join(answers).encode()

def learn(work,pair,ref,events,seed,note):
    oracle=compute_oracle(ref)
    extractor=pair+'''\nfn main() {
        each a in 64u { each b in 64u { print(show(charge(a,b))); } }
    }'''
    codec,ext=application(work,'extract',extractor)
    _,dump=invoke([codec],b'',work)
    values=list(map(int,dump.splitlines()))
    assert len(values)==4096
    matrix=[tuple(values[i:i+64]) for i in range(0,len(values),64)]
    assert matrix==oracle
    programs=controls(pair)
    record=dict(pair=pair,note=note,seed=seed,extract=ext,search={},artifacts={})
    for label in ['random','guided']:
        result=synthesize(matrix,seed,label=='guided')
        record['search'][label]=result
        for i,choice in enumerate(result['best']):
            programs[label+str(i)]=emit(choice['steps'])
    apps={}
    for label,s in programs.items():
        apps[label],record['artifacts'][label]=application(work,label,s)
    tiny=requests(oracle,events,seed+77,[(i,i%3) for i in [0,1,2,7,21,64,117,383,769]],True)
    record['sanity']=blocks(work,apps,tiny,3,seed)
    del apps['pairs']
    calibration=requests(oracle,events,seed+13,[(50311,0),(51007,0),(65039,0),(76537,0)])
    score=record['calibration']=blocks(work,apps,calibration,6,seed+37)
    def cpus(k): return median(x['cpu_us'] for x in score[k])
    record['selected']={prefix:min([k for k in apps if k.startswith(prefix)],key=cpus,default='hist')
                          for prefix in ('random','guided')}
    record['choice']=min(['hist',*record['selected'].values()],key=cpus)
    # No further changes to candidates or selection after this point.
    record['frozen']=sha(json.dumps([record['choice'],record['artifacts']]).encode())
    blindseed=int(record['frozen'][:16],16)
    blindplan=[(13457,1),(34117,2),(55301,1),(61603,2),(70313,1),(97009,2)]
    holdout=requests(oracle,events,blindseed,blindplan)
    record['blind']=dict(plan=blindplan,stdin=sha(holdout[0]),answer=sha(holdout[1]),
                         runs=blocks(work,apps,holdout,12,blindseed))
    return record

def report(rec):
    print(rec['note'])
    for k,s in rec['search'].items():
        print(k,len(s['attempts']),'proposals',s['first'],'to first exact',s['solutions'],
              'distinct decompositions',round(s['cpu_s'],3),'s',
              [(p['width'],p['cost']) for p in s['best']])
    print('selection',rec['selected'],'frozen',rec['choice'])
    data=rec['blind']['runs']
    print('candidate  CPU_us  wall_us   rssKiB  buildCPU_us  bytes  hist/t CPU  hist/t wall  CPUwins')
    for label,runs in data.items():
        m=lambda name:median(x[name] for x in runs)
        ratio=lambda name:[a[name]/b[name] for a,b in zip(data['hist'],runs,strict=True)]
        c=ratio('cpu_us');w=ratio('wall_ns')
        print(f"{label:9s} {m('cpu_us'):7.0f} {m('wall_ns')/1000:8.0f} {m('rss_bytes')/1024:8.0f}",
              f"{rec['artifacts'][label]['build']['cpu_us']:10d} {rec['artifacts'][label]['bytes']:8d}",
              f"{median(c):10.3f} {median(w):10.3f} {sum(x>1 for x in c)}/{len(c)}")

def demo():
    return ('fn charge(a: u32, b: u32) -> u32 { return (a & 7u) * (b >> 3u) + (b & 3u) + 4u; }',
            lambda a,b:(a&7)*(b>>3)+(b&3)+4,'synthetic development sample')

def stream(seed,n,mode):
    r=random.Random(seed)
    return [r.randrange(64) for _ in range(n)]

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='report':
        for path in sys.argv[2:]:
            report(json.loads(Path(path).read_bytes()))
        sys.exit(0)
    assert mode in ['demo','mystery','mystery2']
    engine=dig(Path(__file__))
    if mode!='demo':
        meta=json.loads(Path(sys.argv[3]).read_bytes())
        assert engine==meta['engine']
        mod=importlib.import_module(mode)
        assert dig(Path(mod.__file__))==meta[mode]
    seed=int(engine[:16],16)
    pair,ref,note=demo() if mode=='demo' else mod.task(seed)
    with tempfile.TemporaryDirectory(prefix='gb-discover-') as folder:
        record=learn(Path(folder),pair,ref,stream if mode=='demo' else mod.events,seed,note)
    record.update(engine=engine,platform=platform.platform(),mode=mode,compiler=dig(ROOT/'build/goodboy-cc'))
    if mode!='demo': record.update(problem=meta[mode])
    out=Path(sys.argv[2])
    out.write_text(json.dumps(record,separators=(',',':'))+'\n')
    out.with_suffix('.boy').write_text(record['artifacts'][record['choice']]['text'])
    report(record)
