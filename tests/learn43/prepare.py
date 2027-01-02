"""Write a self-contained lab from the frozen Goodboy core and development cases."""
from pathlib import Path
import subprocess as sp,sys
here=Path(__file__).resolve().parent
root=here.parents[1]
out=Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
def read(f):return (root/'compiler'/f).read_text()
def put(n,s): (out/n).write_text(s)
core=read('concept.h').split('static int k_absorb(')[0]
core+=read('concept_dream.h').split('static int kd_loss(')[0]
core+=read('concept_search.h').split('static int k_cmd(')[0].replace('#include "concept_queue.h"',read('concept_queue.h').replace('#include "guide.h"',read('guide.h')))
put('core.h',core)
for src,dst in [('driver.c','driver.c'),('empty.h','policy.h'),('practice.py','practice.py'),('interface.md','README.md')]:
    put(dst,(here/src).read_text())
put('judge.c',(here.parent/'native43/judge.c').read_text())
def make(bank,start,n):
    exe=out/bank
    sp.run(['cc','-std=c11','-O2',here.parent/f'native43/{bank}.c','-o',exe],check=True)
    cases=b''
    for i in range(start,start+n):
        args=[i,849221+i] if bank!='imagine' else [root/'evidence/native43/guide/pilot.db',12061+i]
        cases+=sp.check_output([exe,*map(str,args)])
    exe.unlink()
    return cases
(out/'course.txt').write_bytes(make('course',1,100))
(out/'dev.txt').write_bytes(make('exams',101,16)+make('outside',201,12)+make('imagine',1,64))
