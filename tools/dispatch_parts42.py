"""Keep orders identical while removing detail output or isolating ranking."""
from argparse import ArgumentParser
from pathlib import Path
import random
import resource
from statistics import median
from subprocess import run, PIPE
from tempfile import TemporaryDirectory
from dispatch42 import SOURCE, manifest

# Requests compute a trace over the full lane plan and its final cursor.
# The pure Python model checks stable order without constructing the sorted list.
PLAN = """job plan(lane: u32, n: u32) -> u32 {
    rank lanes, queue by i in n {
        lane = (lane + 1u) & 7u;
        yield lane;
    }
    fold trace from lane by j in n times 137u {
        let k = queue[j];
        yield lanes[k] + k;
    }
    return trace;
}
"""


def plan(x,n):
    out = (x+n)%8 if n else x
    for k in range(8):
        for i in range((k-x-1)%8,n,8):
            out = (137*out + k + i) & 0xffffffff
    return f'{out:08x}\n'


def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def invoke(app,args,stdin,want):
    t=cpu()
    proc=run([app,*args],input=stdin,stdout=PIPE,check=True,timeout=30)
    elapsed=round((cpu()-t)*1e6)
    assert proc.stdout == want, (app,proc.stdout[:80],want[:80])
    return elapsed


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path)
    p.add_argument('candidate',type=Path)
    args = p.parse_args()
    rng=random.Random(2027010133)
    text=SOURCE.read_text()
    summary='\n'.join(line for line in text.splitlines() if 'print(show(lanes[' not in line)+'\n'
    assert summary.count('print(')+1==text.count('print(')
    with TemporaryDirectory() as tmp:
        bins={}
        for name,body in [('detail',text),('summary',summary),('plan',PLAN)]:
            src=Path(tmp)/(name+'.boy')
            src.write_text(body)
            for build,cc in enumerate([args.baseline,args.candidate]):
                app=Path(tmp)/(name+str(build))
                run([cc,'release',app,src],check=True,timeout=45)
                bins[name,build]=app
        samples = {key:[] for key in bins}
        for rnd in range(13):
            batch,output=manifest(4093,rng.randrange(8),rng)
            plans=[(rng.getrandbits(32),n) for n in [0,1,2,7,8,9,127,129,4093,8193,62089,125777]*5]
            queries=''.join(f'plan {x} {n}\n' for x,n in plans).encode()
            answers=''.join(plan(x,n) for x,n in plans).encode()
            inputs={'detail':(batch,b'',output),
                    'summary':(batch,b'',b''.join(output.splitlines(True)[-2:])),
                    'plan':([],queries,answers)}
            order=list(bins)
            rng.shuffle(order)
            for key in order:
                time=invoke(bins[key],*inputs[key[0]])
                if rnd:
                    samples[key].append(time)
        for name in ('detail','summary','plan'):
            a,b=samples[name,0],samples[name,1]
            pairs=list(zip(a,b,strict=True))
            print(name, 'baseline vs candidate, CPU us',pairs)
            print('medians',median(a),median(b),'paired speed ratio',round(median(x/y for x,y in pairs),3),
                  'wins',sum(x>y for x,y in pairs),'/',len(pairs))
        for build in [0,1]:
            print('detail minus summary, CPU us, kit',build,
                  median(x-y for x,y in zip(samples['detail',build],samples['summary',build],strict=True)))


if __name__ == '__main__':
    main()
