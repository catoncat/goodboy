"""Rebuild the training curriculum and the frozen Goodboy decision program.

Python only enumerates inputs, starts the public commands, and saves evidence.
The measurements, compared outcomes and learned splits are produced by .boy.
"""
if not __debug__:
    raise RuntimeError('run without Python -O')

from pathlib import Path
import importlib.util
import subprocess as sp
import os, random, sys, tempfile, time

ROOT = Path(__file__).resolve().parents[2]
TEST = ROOT/'tests'/'practice43'
OLD = ROOT/'tests'/'action43'
G = ROOT/'build'/'goodboy'
def run(*args, stdin='', allow=(0,), timeout=60):
    p=sp.run(args, input=stdin, capture_output=True, text=True, timeout=timeout)
    if p.returncode not in allow:
        raise RuntimeError((args,p.returncode,p.stderr[-550:]))
    return p.stdout

def old():
    spec = importlib.util.spec_from_file_location('previous', OLD/'check.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    yield 'ferry',ROOT/'examples/action_ferry.boy',[[str(i)] for i in range(7,13)]
    yield 'loop', OLD/'independent/1/loop.boy', [['clear','15'],['masked','15'],['clear','14']]
    yield 'moon', OLD/'independent/3/moon.boy', [[str(i),s] for s in ('narrow','wide') for i in range(7,16)]
    yield 'slides', OLD/'independent/2/slides.boy', [[str(i)] for i in range(16,25)]
    yield 'table', OLD/'table.boy', [[str(n),str(t),''.join(str(v) for row in table for cell in row for v in cell)] for n,t,table in m.cases()]

def remember(text):
    return run(G,'remember',stdin=text).strip()

def fit(dest):
    dest.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='gb-lessons-') as d:
        rows=[]
        for name,model,cases in old():
            teacher=Path(d)/name
            run(G,'practice','--size',teacher,model)
            for args in cases:
                rows.append(run(teacher,*args))
            print(name,len(rows),remember(''.join(rows)),flush=True)
        joined=''.join(rows)
        plan=remember(joined)
        assert remember(''.join(reversed(rows)))==plan
        (dest/'course.txt').write_text(joined)
        (dest/'course.mem').write_text(plan+'\n')
        # Keep all measured loss vectors intact and permute their associations.
        rng=random.Random(412713)
        values=[r.split()[6:] for r in rows]
        rng.shuffle(values)
        control=''.join(' '.join(r.split()[:6]+v)+'\n' for r,v in zip(rows,values))
        (dest/'shuffled.mem').write_text(remember(control)+'\n')
        print('shuffled',remember(control))
        print('training wall seconds incl compilation and controls',round(time.monotonic()-start,3))

if __name__=='__main__':
    fit(Path(sys.argv[1]))
