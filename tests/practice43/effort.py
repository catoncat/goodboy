"""Train offline. All work estimates, memory updates and choices run in .boy."""
from collections import Counter
from pathlib import Path
import csv, random, sys, tempfile, time
from train import G, TEST, run, remember, old
from evaluate import groups, FIRST, SECOND, F

def examples():
    yield from old()
    yield from groups('first',FIRST)
    yield from groups('confirm',SECOND)

def fixed(k):
    return '9399'+str(k).zfill(2)+'9900'*6

def train(dest):
    dest.mkdir(exist_ok=True,parents=True)
    start=time.monotonic()
    rows=[]
    progress=[]
    with tempfile.TemporaryDirectory(prefix='gb-study-') as tmp:
        for name,model,cases in examples():
            teacher=Path(tmp)/name
            run(G,'practice',teacher,model)
            rows.extend(run(teacher,*args) for args in cases)
            learned=remember(''.join(rows))
            progress.append(f'{name}\t{len(rows)}\t{learned}\n')
            print(name,len(rows),learned,flush=True)
    spent=time.monotonic()-start
    text=''.join(rows)
    mem=remember(text)
    (dest/'course.mem').write_text(mem+'\n')
    (dest/'course.txt').write_text(text)
    (dest/'growth.tsv').write_text('after\tcount\tmemory\n'+''.join(progress))
    costs=[list(map(int,r.split()[6:])) for r in rows]
    assert all(len(r)==25 for r in costs)
    choices=[*range(20),*range(21,26)]
    by_method=dict(zip(choices,map(sum,zip(*costs))))
    single=min(choices,key=by_method.get)
    (dest/'fixed.mem').write_text(fixed(single)+'\n')
    random.Random(412713).shuffle(costs)
    shuffled=remember(''.join(' '.join(r.split()[:6]+list(map(str,v)))+'\n' for r,v in zip(rows,costs)))
    (dest/'shuffled.mem').write_text(shuffled+'\n')
    assert remember(''.join(rows[::-1]))==mem
    print('fixed',single,'shuffled',shuffled,'training cost totals',by_method)
    print('wall seconds including teacher and checkpoint compilation',round(spent,3))

if __name__=='__main__':train(Path(sys.argv[1]))
