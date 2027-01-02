"""Transmit interactions only. Independent of all tasks and labels."""
import random, struct
from pathlib import Path
r=random.Random(537810)
def panels():
    for f in [max,min,lambda a,b:a*b,lambda a,b:a-b,lambda a,b:a+b,lambda a,b:abs(a)]:
        grid=[(a,b) for a in [-7,-3,-1,0,1,2,5,8] for b in [-8,-4,-1,0,1,3,5,9]]
        r.shuffle(grid)
        yield [(u,v,f(u,v)) for u,v in grid]
def emit(label,data):
    Path(label+'.bin').write_bytes(b''.join(struct.pack('bbb',*row) for p in data for row in p))
data=list(panels()); emit('bytes',data);emit('empty',[])
emit('random',[[tuple(r.randint(-100,100) for x in row) for row in panel] for panel in data])
for p in data:
    zz=[z for u,v,z in p];r.shuffle(zz)
    p[:]=[(u,v,z) for (u,v,_),z in zip(p,zz)]
emit('shuffle',data)
