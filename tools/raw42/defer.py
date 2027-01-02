"""Reconsider when a pair must be paid. Resolve only the order-sensitive residual online."""
from discover import (HERE,ROOT,sha,dig,CC,word,literal,controls,mainbody,compute_oracle,
                      blocks,requests,application,invoke,report)
from collections import Counter
from pathlib import Path
from statistics import median
import tempfile,importlib,json,sys,time,random

N=64
V=range(N)
def balance(m,p,rng):
    # A trail consumes each edge once. A temporary vertex makes all degrees
    # even, so deleting its arcs leaves indegree within one of outdegree.
    h=[[m[a][b]-p[a] for b in V] for a in V]
    adjacent=[set() for _ in range(N+1)]
    for a in V:
        for b in range(a):
            if h[a][b]!=h[b][a]:
                adjacent[a].add(b);adjacent[b].add(a)
    for a in V:
        if len(adjacent[a])%2:
            adjacent[a].add(N);adjacent[N].add(a)
    lanes=[[] for _ in V]
    for start in V:
        a=start
        while adjacent[a]:
            b=rng.choice(sorted(adjacent[a]))
            adjacent[a].remove(b);adjacent[b].remove(a)
            if a<N and b<N:
                lanes[b].append((a,h[a][b]-h[b][a]))
                h[a][b]=h[b][a]
            a=b
        assert a==start
    assert not any(adjacent) and max(map(len,lanes))<=32
    # Independent exact algebra over integers before lowering to unsigned words.
    for b in V:
        corr=dict(lanes[b])
        for a in V:
            assert h[a][b]==h[b][a]
            assert m[a][b]==p[a]+h[a][b]+corr.get(a,0)
    return lanes

def find(m,seed,smart):
    start=time.process_time()
    rng=random.Random(seed)
    p=[0]*N;log=[];solutions={}
    def neighborhood(a):
        return Counter(m[a][b]-m[b][a]+p[b] for b in V if a!=b)
    def mismatch(a): return sum((m[a][b]-p[a])!=(m[b][a]-p[b]) for b in V)
    def keep():
        deg=list(map(mismatch,V))
        key=(max(deg)+1>>1,sum(deg)//2,sum(bool(x) for x in p))
        solutions.setdefault(key,p.copy())
        return key
    keep()
    recent=[]
    for i in range(144):
        if smart:
            # Prefer the worst remaining equation frontier, then rotate away
            # from recently attempted vertices even when a move was rejected.
            eligible=[a for a in V if a not in recent]
            rng.shuffle(eligible)
            a=max(eligible,key=mismatch)
            recent=(recent+[a])[-48:]
        else: a=rng.randrange(N)
        choices=neighborhood(a)
        before=p[a]
        top=max(choices.values())
        options=sorted(x for x,y in choices.items() if y==top and abs(x)<=65535)
        if options and choices[before]<top:
            p[a]=rng.choice(options)
        log.append([a,before,p[a],*keep()])
    best=[]
    for key in sorted(solutions)[:2]:
        p=solutions[key]
        lanes=balance(m,p,rng)
        k=max(map(len,lanes))
        best.append(dict(width=k,cost=sum(map(len,lanes)),p=p,lanes=lanes))
    return dict(attempts=log,first=0,solutions=len(solutions),best=best,cpu_s=time.process_time()-start)

def generate(pair,w):
    width=w['width']
    lines=['let base = new u32[4096u];','let tag = new u32[64u];']
    for i,x in enumerate(w['p']):
        if x: lines.append(f'tag[{i}u] = {literal(x)};')
    lines.append('each i in 64u { each q in 64u { base[i * 64u + q] = charge(i,q) - tag[i]; } }')
    state='let seen = new u32[64u];'
    take=[];put=[]
    if any(w['p']):
        state+=' var prefix = 0u;'
        take.append('paid = paid + prefix;')
        put.append('prefix = prefix + tag[x];')
    if width:
        lines.append(f'let op = new u32[{64*width}u];')
        for b,lane in enumerate(w['lanes']):
            for j,(a,value) in enumerate(lane):
                assert -(1<<18)<=value<(1<<18)
                instruction=((value&0x7ffff)<<6)|a
                lines.append(f'op[{b*width+j}u] = {literal(instruction)};')
        lines.append(f'''each b in 64u {{
        each t in {width}u {{
            let inst = op[b * {width}u + t];
            let index = (inst & 63u) * 64u + b;
            base[index] = base[index] - (((inst >> 6u) ^ 262144u) - 262144u);
        }}
    }}''')
        take.append(f'''each t in {width}u {{
                let inst = op[x * {width}u + t];
                let change = ((inst >> 6u) ^ 262144u) - 262144u;
                paid = paid + seen[inst & 63u] * change;
            }}''')
    put.append('seen[x] = seen[x] + 1u;')
    s=mainbody('\n    '.join(lines),state,'\n            '.join(take+put))
    post='''each a in 64u {
            let count = seen[a];
            let twins = (count >> 1u) * (count - 1u + (count & 1u));
            paid = paid + twins * base[a * 65u];
            each b in a { paid = paid + count * seen[b] * base[a * 64u + b]; }
        }
        '''
    return pair+s.replace('print(show(paid));',post+'print(show(paid));')

def explore(mode,meta,work):
    assert dig(Path(__file__))==meta['third'] and dig(HERE/'discover.py')==meta['engine']
    assert dig(HERE/(mode+'.py'))==meta[mode]
    mod=importlib.import_module(mode)
    seed=int(meta['engine'][:16],16)
    pair,ref,note=mod.task(seed)
    oracle=compute_oracle(ref)
    src=pair+'\nfn main() { each a in 64u { each b in 64u { print(show(charge(a,b))); } } }'
    app,extract=application(work,'extract',src)
    _,dump=invoke([app],b'',work)
    values=list(map(int,dump.splitlines()))
    m=[tuple(values[i:i+64]) for i in range(0,len(values),64)]
    assert m==oracle
    programs=controls(pair)
    rec=dict(mode=mode,note=note,seed=seed,pair=pair,engine=meta['third'],problem=meta[mode],
             extract=extract,search={},artifacts={})
    if mode!='mystery4':
        previous=json.loads((ROOT/'evidence/v42'/('second-'+mode+'.json')).read_bytes())
        assert previous['pair']==pair
        if previous['choice']!='hist': programs['previous']=previous['artifacts'][previous['choice']]['text']
    for label in ['random','guided']:
        s=rec['search'][label]=find(m,seed,label=='guided')
        for i,w in enumerate(s['best'][:1]): programs[label+str(i)]=generate(pair,w)
    apps={}
    for label,s in programs.items():
        apps[label],rec['artifacts'][label]=application(work,label,s)
    tiny=requests(oracle,mod.events,seed+100,[(i,i%3) for i in [0,1,2,9,34,113,209,683]],True)
    rec['sanity']=blocks(work,apps,tiny,3,seed)
    del apps['pairs']
    calibration=requests(oracle,mod.events,seed+927,[(59611,0),(60013,0),(71003,0),(85003,0)])
    scores=rec['calibration']=blocks(work,apps,calibration,6,seed+43)
    rec['selected']={k:k+'0' for k in ['random','guided']}
    rec['choice']=min(apps,key=lambda k:median(x['cpu_us'] for x in scores[k]))
    rec['frozen']=sha(json.dumps([rec['choice'],rec['artifacts']]).encode())
    seed2=int(rec['frozen'][:16],16)
    plan=[(15913,2),(36691,1),(41803,2),(67407,1),(73809,2),(108233,1)]
    test=requests(oracle,mod.events,seed2,plan)
    rec['blind']=dict(plan=plan,stdin=sha(test[0]),answer=sha(test[1]),runs=blocks(work,apps,test,12,seed2))
    return rec

if __name__=='__main__':
    mode,out,manifest=sys.argv[1:]
    assert mode in ('mystery','mystery2','mystery3','mystery4')
    with tempfile.TemporaryDirectory(prefix='gb-defer-') as d:
        rec=explore(mode,json.loads(Path(manifest).read_bytes()),Path(d))
    Path(out).write_text(json.dumps(rec,separators=(',',':'))+'\n')
    Path(out).with_suffix('.boy').write_text(rec['artifacts'][rec['choice']]['text'])
    report(rec)
