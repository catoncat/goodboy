"""Post-study diagnostic. Frozen choices only, with the original paired acceptance rule."""
from pathlib import Path
import subprocess,tempfile
root=Path(__file__).resolve().parents[2]
here=root/'tests/invariant43'
def read(p): return p.read_text().splitlines()
def both(model,rule,cases,labels):
    raw=subprocess.check_output([model,*rule,'50000'],text=True,input='\n'.join(cases)+'\n')
    got=[row.split()[1] for row in raw.splitlines()]
    if len(got)!=len(labels) or any(g not in ('?',l) for g,l in zip(got,labels)):
        raise ValueError('disagreement with independent labels')
    return {i+1 for i in range(48) if got[i]!='?' and got[i+48]!='?'}
def fmt(ids):
    return ','.join(('A'+str(i)) if i<=24 else ('B'+str(i-24)) for i in sorted(ids)) or '-'
def column(name):
    return sum([read(here/g/(name+'.txt')) for g in ('replayA','replayB')],[])
cases=column('cases')+column('pairs')
labels=column('answers')*2
with tempfile.TemporaryDirectory() as d:
    subprocess.run(['sh',here/'build.sh',root,d],check=True)
    model=Path(d)/'model'
    prior=both(model,['0','0','124','124'],cases,labels)
    print('challenge both gains losses')
    print('prior',len(prior),'- -')
    for line in read(root/'evidence/invariant43/session/keep.txt'):
        if not line.startswith('round '): continue
        stage=int(line.split()[1])-2
        if stage<0: continue
        solved=both(model,line.split()[-5:-1],cases,labels)
        print(stage,len(solved),fmt(solved-prior),fmt(prior-solved))
