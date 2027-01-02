"""Compare old and new numeric jobs using one compiler, one child at a time."""
import argparse
import json
from pathlib import Path
import random
import resource
from statistics import median
import subprocess
import tempfile

JOBS = Path(__file__).resolve().parents[1]/'fighters/goodboy/jobs'


def child_time():
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return (usage.ru_utime + usage.ru_stime) * 1e6


def duel(job, sizes, compiler, previous, folder, rounds):
    apps = {key:folder/key for key in ('old','new')}
    for key,path in apps.items():
        source = (previous if key=='old' else JOBS)/(job+'.boy')
        subprocess.run([compiler,'release',path,JOBS/'aux.boy',source],check=True)
    rng = random.Random(7261793)
    for n in sizes:
        row = {'job':job, 'size':n, 'old':[], 'new':[]}
        for lap in range(rounds+1):
            queries = [f'{job} {rng.getrandbits(32)} {n}\n' for _ in range(8)]
            data = ''.join(queries).encode()
            order = ('old','new') if lap%2 else ('new','old')
            answers = {}
            for key in order:
                start = child_time()
                answers[key] = subprocess.check_output([apps[key]],input=data,timeout=20)
                elapsed = (child_time()-start)/len(queries)
                if lap:
                    row[key].append(round(elapsed,3))
            if answers['old']!=answers['new'] or len(answers['new'].splitlines())!=len(queries):
                raise ValueError((queries,answers))
        ratios = [a/b for a,b in zip(row['old'],row['new'],strict=True)]
        print(f"{job:8} {n:7} {median(row['old']):8.1f} {median(row['new']):8.1f} "
              f"{median(ratios):6.3f} {sum(x>1 for x in ratios)}/{rounds}",flush=True)
        yield row


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler',type=Path,required=True)
    parser.add_argument('--previous',type=Path,required=True,help='unmodified 0.4.1 jobs directory')
    parser.add_argument('--rounds',type=int,default=6)
    parser.add_argument('--out',type=Path,required=True)
    args = parser.parse_args()
    if args.rounds<1:
        parser.error('--rounds must be positive')
    results = []
    print('job         size   old_us   new_us paired wins')
    with tempfile.TemporaryDirectory(prefix='num42-duel-') as folder:
        for job,sizes in [('sieve',(81917,1000000,1297723)),('shapes',(61411,500000,292371))]:
            results.extend(duel(job,sizes,args.compiler.resolve(),args.previous,Path(folder),args.rounds))
    args.out.write_text(json.dumps(results,indent=2)+'\n')
