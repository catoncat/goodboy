"""Use the same order manifest against the released and experimental frontend.

The executable sees only a user-supplied order list. Check every printed row
and the next dispatch cursor. The generator also probes empty queues, exact
multiples, partial rotations, duplicate labels and invalid quantities.
"""
import argparse
from pathlib import Path
import random
from statistics import median
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'tests/dispatch42.boy'


def manifest(n, last, rng):
    labels = ['coffee', 'green tea', 'brass', '配件', '42', 'tea']
    batch = [(rng.choice(labels), rng.randrange(1, 500)) for _ in range(n)]
    rows = [(last + i + 1) % 8 for i in range(n)]
    expected = [f'{rows[i]} {batch[i][0]} {batch[i][1]}'
                for i in sorted(range(n),key=rows.__getitem__)]
    expected.extend([f'units {sum(q for _,q in batch)}', f'last {(last+n)%8}'])
    return ([str(last), *(s for k,v in batch for s in (k,str(v)))],
            ('\n'.join(expected)+'\n').encode())


def run(app, values):
    p = subprocess.run([app,*values[0]],stdout=subprocess.PIPE,check=True,timeout=20)
    assert p.stdout == values[1], (app,p.stdout[:150],values[1][:150])


def verify(compiler, folder, cases):
    emitted = subprocess.check_output([compiler,'emit',SOURCE],text=True)
    line = next(line for line in emitted.splitlines() if 'RC_PROVEN_' in line)
    print('lowering',line)
    assert 'RC_FOLD_WITH(' in emitted
    for mode in ('build','release'):
        app = folder/mode
        subprocess.run([compiler,mode,app,SOURCE],check=True,timeout=60)
        for case in cases:
            run(app,case)
        bad = [[], ['8'], ['2','unpaired'], ['1','zero','0'],
               ['0','a','4294967295','b','1'], ['0','a','-5']]
        for args in bad:
            p = subprocess.run([app,*args],capture_output=True,timeout=5)
            assert p.returncode == 1, (args,p)
        print(mode, len(cases),'manifests and',len(bad),'input errors passed')
    return app


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('compiler',type=Path,nargs='?',default=ROOT/'build/goodboy')
    ap.add_argument('--candidate',type=Path)
    ap.add_argument('--seed',type=int,default=120518774)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    cases = [manifest(n,rng.randrange(8),rng) for n in
             [0,1,2,3,4,5,7,8,9,15,16,17,31,32,33,127,128,129,2049]]
    cases += [manifest(25,i,rng) for i in range(8)]
    with TemporaryDirectory() as tmp:
        apps = []
        for name,cc in [('current',a.compiler),('candidate',a.candidate)]:
            if cc is None:
                continue
            folder = Path(tmp)/name
            folder.mkdir()
            print(name)
            apps.append(verify(cc.resolve(),folder,cases))
        if len(apps) == 2:
            import resource
            def cpu():
                r=resource.getrusage(resource.RUSAGE_CHILDREN)
                return r.ru_utime + r.ru_stime
            for length in (53,4093):
                pairs=[]
                for j in range(13):
                    case=manifest(length,rng.randrange(8),rng)
                    order = apps if j%2 else apps[::-1]
                    timed={}
                    for app in order:
                        t=cpu()
                        run(app,case)
                        timed[app]=round((cpu()-t)*1e6)
                    if j: pairs.append([timed[app] for app in apps])
                print('orders per batch',length,'CPU us',pairs)
                print('median paired speed ratio',round(median(x/y for x,y in pairs),3),
                      'wins',sum(x>y for x,y in pairs),'/',len(pairs))


if __name__=='__main__':
    main()
