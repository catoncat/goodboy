"""Cross-check the rank statement on unrelated generated inputs."""
import subprocess
import sys
from pathlib import Path
mask=2**32-1
inputs=[]
rows=[]
for seed in (0, 71013, 0xfeedbeef, mask):
    for n in (0,1,23,32,33,255,256,257,1024,8193,66017):
        inputs.append(f'{seed}\n{n}\n')
        a=[((seed+73939*(i+1))*(i+7)) & 255 for i in range(n)]
        value=seed+73939*n
        for j,pos in enumerate(sorted(range(n),key=a.__getitem__)):
            value=(value*137+(j+5)*a[pos]+pos)&mask
        rows.append((f'names {seed} {n}',value))
        a=[((seed+1859910241*(i+1))&mask)>>22 for i in range(n)]
        value=0
        for i in sorted(reversed(range(n)),key=a.__getitem__):
            value=(value*33+a[i]+i)&mask
        rows.append((f'buckets {seed} {n}',value))
        rows.append((f'sparse {seed} {n}',min((seed ^ (65537*i & mask) for i in range(n)),default=0)))
answers=subprocess.check_output([Path(sys.argv[1]).resolve()],input=''.join(inputs),text=True)
for (q,value),got in zip(rows,answers.splitlines(),strict=True):
    if str(value)!=got: raise ValueError((q,value,got))
print(len(rows),'rank cases matched across 3 independent consumers')
