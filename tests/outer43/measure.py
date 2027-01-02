from ruler import discover
from pathlib import Path
from collections import Counter
import csv,itertools,random,sys,time,json,importlib.util
T=Path(__file__).resolve().parent
E=T.parents[1]/'evidence/outer43'
def dev(i):
    shape=[(19,),(4,6),(3,3,3),(3,5),(23,)][i]
    pos=list(itertools.product(*(range(n) for n in shape)));index={x:j for j,x in enumerate(pos)}
    rng=random.Random(9178+i)
    delta=[tuple(int(j==k) for k in range(len(shape))) for j in range(len(shape))]
    while len(delta)<8:delta.append(rng.choice(pos))
    def apply(a,x):
        if i==3 and a==7:return tuple((z*2+b)%n for z,b,n in zip(x,delta[a],shape))
        if i==4 and a>=4:return ((x[0]**2+a)%shape[0],)
        return tuple((z+b)%n for z,b,n in zip(x,delta[a],shape))
    return [[index[apply(a,x)] for x in pos] for a in range(8)]
def check(table,seed,version):
    n=len(table[0]);rng=random.Random(seed)
    signals=[object() for _ in range(n)];buttons=[object() for _ in table]
    # No ordinal, string, coordinates or operation names enter the learner.
    origin=signals[0]
    truth={(signals[i],b):signals[z] for b,row in zip(buttons,table) for i,z in enumerate(row)}
    rng.shuffle(signals);rng.shuffle(buttons)
    calls=[];quota=2*(n+len(buttons))
    def ask(x,b):
        calls.append((x,b));assert len(calls)<=quota
        return truth[x,b]
    t=time.process_time_ns()
    seen,pred,names,loop,log=discover(origin,signals,buttons,ask,quota,version)
    dt=(time.process_time_ns()-t)//1000
    assert set(seen)==set(calls) and len(calls)==len(seen)
    remain={k:v for k,v in truth.items() if k not in seen}
    correct=sum(pred.get(k)==v for k,v in remain.items())
    wrong=sum(k in pred and pred[k]!=v for k,v in remain.items())
    # Same prompts but an arbitrary display order used as a cyclic unit.
    display={x:i for i,x in enumerate(signals)}
    naive=sum(signals[(display[x]+display[seen[origin,b]]-display[origin])%n]==v for (x,b),v in remain.items())
    tags={x:'s'+str(i) for i,x in enumerate(signals)}
    tags.update({b:'b'+str(i) for i,b in enumerate(buttons)})
    info={'seed':seed,'origin':tags[origin],'sizes':loop,'sample':[[tags[x],tags[b],tags[seen[x,b]]] for x,b in calls],
          'map':{tags[x]:v for x,v in names.items()},'history':[[tags.get(x,x) for x in ev] for ev in log],
          'held':[[tags[x],tags[b],tags[pred[x,b]] if (x,b) in pred else None,tags[v]] for (x,b),v in remain.items()]}
    return [len(names),n,len(buttons),len(calls),len(remain),correct,wrong,len(remain)-correct-wrong,naive,dt],info
def run(out,blind):
    out.mkdir()
    if blind:
        spec=importlib.util.spec_from_file_location('held',E/'authors/W/worlds.py')
        w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
    with (out/'scores.csv').open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('world version seed covered states buttons queries held pass wrong none arbitrary cpu_us'.split())
        for i in range(3 if blind else 5):
            table=w.world(i) if blind else dev(i)
            for version in (1,2):
                stats=[]
                for j in range(40):
                    seed=798456+1000*i+j
                    row,info=check(table,seed,version)
                    if j==0:(out/f'{i}-{version}.json').write_text(json.dumps(info,indent=1)+'\n')
                    stats.append(row);writer.writerow((i,version,seed,*row))
                print(i,version,len(table[0]),len(table),[sum(a) for a in zip(*stats)][3:],flush=True)
if __name__=='__main__':run(Path(sys.argv[1]).resolve(),len(sys.argv)>2)
