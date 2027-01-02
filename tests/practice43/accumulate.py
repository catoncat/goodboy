"""Second curriculum. The first five externally supplied families are now development inputs."""
import os, sys, time, random, tempfile
from pathlib import Path
from train import G, TEST, run, remember, old
from evaluate import groups, FIRST

def fit(dest):
    dest.mkdir(exist_ok=True,parents=True)
    start=time.monotonic()
    rows=[]
    with tempfile.TemporaryDirectory(prefix='gb-accumulate-') as tmp:
        for name,model,cases in [*old(),*groups('first',FIRST)]:
            teacher=Path(tmp)/name
            run(G,'practice','--behavior',teacher,model)
            rows.extend(run(teacher,*args) for args in cases)
            print(name,len(rows),remember(''.join(rows)),flush=True)
    train=''.join(rows)
    mem=remember(train)
    (dest/'course.mem').write_text(mem+'\n')
    (dest/'course.txt').write_text(train)
    # Preserve features and loss vectors, cut only the link between them.
    shuffled=[r.split()[17:] for r in rows]
    random.Random(412713).shuffle(shuffled)
    corrupted=''.join(' '.join(r.split()[:17]+v)+'\n' for r,v in zip(rows,shuffled))
    control=remember(corrupted)
    (dest/'shuffled.mem').write_text(control+'\n')
    assert remember(''.join(rows[::-1]))==mem
    print('shuffled',control)
    print('training wall seconds incl compilation and controls',round(time.monotonic()-start,3))

if __name__=='__main__': fit(Path(sys.argv[1]))
