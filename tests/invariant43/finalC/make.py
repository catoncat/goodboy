"""Write the 24 predeclared shutter settings, paired descriptions and oracle answers."""
from pathlib import Path
import os
import sys

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("ROOT", Path.cwd())).resolve()
if not (ROOT/'tests/experience43/judge.py').is_file():
    for d in HERE.parents:
        if (d/'tests/experience43/judge.py').is_file():
            ROOT = d
            break
    else:
        ROOT = Path.home()/'Documents/ChatGPT/racce'
sys.path.insert(0,str(ROOT/'tests/experience43'))
from judge import reference

# Position counts. Each pulse has a signed displacement for each carriage.
RIGS = [
    (5, 5, [(1, 1), (-1, -1), (2, 2)]),
    (6, 8, [(1, 1), (-1, -1), (-2, -2)]),
    (7, 6, [(1, 2), (-1, -1), (0, -1)]),
    (8, 7, [(1, -1), (-1, 1), (-2, 0)]),
    (8, 8, [(-1, -1), (1, 1), (1, 0), (0, -1), (-1, 1)]),
    (7, 8, [(-1, 1), (2, -1), (-1, 0), (0, 1)]),
]

def move(p, step, size):
    return max(0,min(size-1,p+step))

def encode(rows, goal):
    return ' '.join(map(str,[len(goal),len(rows),*sum(rows,[]),*goal]))

def render(a,b,pulses,target):
    # Disjoint encoder namespaces, goal for each possible initial reading.
    x,y=target
    rows=[]
    for da,db in pulses:
        first=[move(i,da,a) for i in range(a)]
        second=[a+move(j,db,b) for j in range(b)]
        rows.append(first+second)
    separate=encode(rows,[x]*a+[a+y]*b)
    # One encoder observing both shafts at once. Every pair is admissible.
    joint=[]
    for da,db in pulses:
        joint.append([move(i,da,a)*b+move(j,db,b)
                      for i in range(a) for j in range(b)])
    combined=encode(joint,[x*b+y]*(a*b))
    return separate,combined

def generate():
    for a,b,pulses in RIGS:
        for target in [(1,1), (a-2,1), (1,b-2), ((a-1)//2,b//2)]:
            yield render(a,b,pulses,target)

def main():
    assert __debug__
    cases,pairs=map(list,zip(*generate()))
    assert len(set(cases))==len(set(pairs))==24
    # No candidate policy is run. Only the original input goes to the oracle.
    answers=[reference(s) for s in cases]
    if '?' in answers:
        raise RuntimeError(f"unresolved reference at lines {[i+1 for i,w in enumerate(answers) if w=='?']}")
    assert '-' in answers and any(w!='-' for w in answers)
    for name,rows in [('cases',cases),('pairs',pairs),('answers',answers)]:
        (HERE/(name+'.txt')).write_text('\n'.join(rows)+'\n')
    print(len(answers))

if __name__=='__main__':
    main()
