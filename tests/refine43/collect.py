"""Collect frozen old lessons and their native counterfactual evidence."""
from pathlib import Path
import sys, subprocess as sp, tempfile, time, csv
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/practice43'))
from train import run, G
from effort import examples
from evaluate import F
R=ROOT/'evidence/refine43'
T=ROOT/'tests/refine43'
BUILD=ROOT/'tools/refine43/build.sh'

def collect(destination):
    start=time.monotonic()
    previous=(F/'final/course.txt').read_text().splitlines()
    memory=(F/'final/course.mem').read_text()
    count=0
    destination.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(prefix='gb-edit-') as tmp,(destination/'pairs.txt').open('x') as o,(destination/'index.tsv').open('x') as pos:
        pos.write('lesson\tfamily\tindex\n')
        for name,model,cases in examples():
            exe=Path(tmp)/name
            run('sh',BUILD,'sample',exe,model)
            for i,args in enumerate(cases):
                result=run(exe,*args,stdin=memory,timeout=80)
                lines=result.splitlines()
                assert lines[0].startswith('box ') and lines[1].startswith('pair ') and lines[-1]=='end', (name,i,lines[:2])
                assert lines[2]==previous[count],(name,i,lines[2],previous[count])
                o.write(result)
                pos.write(f'{count}\t{name}\t{i}\n')
                count+=1
            print(name,count,'original physical costs matched',flush=True)
            o.flush();pos.flush()
    assert count==len(previous)==553
    print('seconds including compilation',round(time.monotonic()-start,3))

if __name__=='__main__':
    collect(Path(sys.argv[1]))
