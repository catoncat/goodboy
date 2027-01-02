"""Recompute a paired v94 curriculum. The second experiment sees the first exam."""
from pathlib import Path
import sys,tempfile
from time import monotonic
from collect import ROOT, R, T, F, G, run, examples
from exam import cases
H=ROOT/'tools/refine43/build94.sh'
STUDY=R/'probe'
VARIANTS={'paired':(), 'originals':('--originals',),'scale':('--scale-only',),
          'ungrouped':('--ungrouped',),'plain':('--originals','--scale-only')}

def measure(dest):
    old=(R/'study/pairs.txt').read_text().split('end\n')
    parent=(R/'study/parent.mem').read_text()
    count=0
    with tempfile.TemporaryDirectory(prefix='gb-struct-') as tmp,(dest/'pairs.txt').open('x') as out, (dest/'index.tsv').open('x') as index:
        index.write('lesson\tfamily\tindex\n')
        for name,model,inputs in [*examples(),*sorted(cases(T/'held'))]:
            exe=Path(tmp)/name
            run('sh',H,'study',exe,model)
            for i,args in enumerate(inputs):
                text=run(exe,*args,stdin=parent)
                lines=text.splitlines()
                assert lines[-1]=='end'
                if count<553:
                    before=old[count].splitlines()
                    assert len(lines)==len(before)+1 and lines[:2]==before[:2]
                    for a,b in zip(before[2:],lines[2:-1]):
                        fields=b.split()
                        assert fields[0]=='94' and len(fields)==48
                        assert a.split()[1:]==fields[1:6]+fields[23:]
                out.write(text)
                index.write(f'{count}\t{name}\t{i}\n')
                count+=1
            print(name,count,flush=True)
    assert count==622

def fit(dest):
    data=(dest/'pairs.txt').read_text()
    with tempfile.TemporaryDirectory(prefix='gb-fit-') as tmp:
        binary=Path(tmp)/'fit'
        run(G,'release',binary,ROOT/'tools/refine43/fit.boy')
        for name,opts in VARIANTS.items():
            trace=run(binary,*opts,'--trace',stdin=data)
            mem=run(binary,*opts,stdin=data)
            assert trace.splitlines()[-1]==mem.strip()
            print(name,mem.strip(),flush=True)
            (dest/(name+'.mem')).write_text(mem)
            (dest/(name+'.trace')).write_text(trace)

if __name__=='__main__':
    out=Path(sys.argv[1])
    out.mkdir(exist_ok=True,parents=True)
    start=monotonic()
    if '--fit-only' not in sys.argv: measure(out)
    fit(out)
    print('elapsed',round(monotonic()-start,3))
