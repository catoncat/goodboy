"""Additional unseen sizes for the frozen release, kept outside the official run."""
import argparse
import json
from pathlib import Path
import random
import runpy
from statistics import geometric_mean, median
import subprocess
import tempfile

from duel import measure

# Include non-multiples, off-by-one working sets, and both smaller and larger jobs.
SIZES = {
    'mix': ('452797','1371389'), 'nbody': ('8191','23173'),
    'matrix': ('81','137'), 'sieve': ('230113','1178027'),
    'sort': ('32017','131111'), 'words': ('11777','64203'),
    'route': ('9501','25313'), 'life': ('73 13','151 23'),
    'trees': ('12 5','15 3'), 'shapes': ('111617','659337'),
    'lru': ('151 51781','1231 122093'), 'snapshots': ('4099','12971'),
    'parse': ('1707 19','4313 47'), 'vm': ('20219','73419'),
    'markdown': ('1237','3719'), 'squeeze': ('8521','132763'),
    'regex': ('9901','24113'), 'bigint': ('101 11','237 41'),
    'json': ('2713','5119'), 'digest': ('96377 1531','520511 2477'),
}

def generate(upstream):
    ref=runpy.run_path(str(upstream/'engine'/'oracle.py'))
    rng=random.Random(0x670EDA3D)
    result={}
    for job,sizes in SIZES.items():
        for tag,size in zip(('small','large'),sizes,strict=True):
            asks=[f'{job} {rng.getrandbits(32)} {size}' for _ in range(4)]
            result[job+'-'+tag]=[(q,ref['answer'](q)) for q in asks]
    return result

def run(data,clock,programs):
    names=[p.name for p in programs]
    if len(set(names))!=len(programs): raise ValueError('use distinct binary names')
    out={}
    with tempfile.TemporaryDirectory() as tmp:
        for i,(label, group) in enumerate(data.items()):
            questions,wants=zip(*group,strict=True)
            row=out[label]={name:[] for name in names}
            for rnd in range(3):
                for p in (programs if (i+rnd)%2 else programs[::-1]):
                    try:
                        row[p.name].append(measure(clock,Path(tmp),p,questions,wants,.07))
                    except (ValueError,subprocess.CalledProcessError) as e:
                        row[p.name].append({'error':str(e)})
    return out

def report(data):
    keys=list(next(iter(data.values())))
    if len(keys)!=2: raise ValueError('expected two programs')
    base,rival=keys
    times={}
    for label,row in data.items():
        errors=[(name,r['error']) for name in keys for r in row[name] if 'error' in r]
        if errors:
            print(label,'unscored:',errors[0])
            continue
        a,b=(median(r['ns'] for r in row[k]) for k in keys)
        times[label]=b/a
        print(f'{label:23s} {base} {a/1000:8.2f} us  {rival} {b/1000:8.2f} us  {b/a:.3f}x')
    for tag in ('small','large',''):
        xs=[r for name,r in times.items() if name.endswith(tag)]
        if xs:
            print(tag or 'combined',f'{sum(x>1 for x in xs)}/{len(xs)} faster, {geometric_mean(xs):.3f}x')
    if len(times)!=len(data): raise SystemExit('not all cases agreed with the reference')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--generate',type=Path)
    p.add_argument('--cases',type=Path)
    p.add_argument('--clock',type=Path)
    p.add_argument('--compare',type=Path,nargs=2)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    if args.generate: result=generate(args.generate)
    elif args.compare:
        result=run(json.loads(args.cases.read_text()),args.clock.resolve(),
                   [path.resolve() for path in args.compare])
    else:
        report(json.loads(args.out.read_text()))
        raise SystemExit
    args.out.write_text(json.dumps(result,indent=1)+'\n')
    if args.compare: report(result)
