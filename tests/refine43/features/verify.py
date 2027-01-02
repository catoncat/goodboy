from collections import Counter
from random import Random
from subprocess import run

def scale(x,n):return 64*x//n if n else 0

def check(worlds, n, m, t, left, mask, grid):
    acts=[[row[a] for row in grid] for a in range(m) if mask[a]=='1']
    edges=[(i,z,d,r) for act in acts for i,(z,d,r) in enumerate(act) if 0<d<=left]
    legal=[act for act in acts if all(0<d<=left for z,d,r in act)
           and len({bool(r) for z,d,r in act})==1]
    sets=[{z for z,d,r in act if 0<d<=left} for act in acts]
    targets={z for _,z,_,_ in edges}
    def answers(act):return Counter(r for z,d,r in act)
    def moves(act):return any(i!=z for i,(z,d,r) in enumerate(act))
    def inside(act):return set(z for z,d,r in act)==set(range(n))
    splits=[a for a in legal if len(answers(a))>=2]
    pure=[a for a in splits if not moves(a)]
    classes=len({tuple(a[i][2] for a in pure) for i in range(n)})
    v=len(edges)
    l=len(legal)
    p=len(acts)
    expected=[n,p,left,1,left//(n+1),scale(v,n*p),scale(l,p),
        scale(min(sum(0<a[i][1]<=left for a in acts) for i in range(n)),p),
        scale(sum(i==z for i,z,d,r in edges),v),scale(sum(z<n for i,z,d,r in edges),v),
        scale(len(targets-set(range(n))),len(targets|set(range(n)))),
        scale(len(targets),v),scale(v-sum(map(len,sets)),v),
        scale(max((n-len({z for z,d,r in a}) for a in legal if not a[0][2]),default=0),n),
        scale(sum(inside(a) and moves(a) for a in legal),l),scale(len(splits),l),
        scale(max((n-max(answers(a).values()) for a in splits),default=0),n),
        scale(classes-1,n-1),scale(len(splits)-len(pure),len(splits)),
        scale(sum(len({d for z,d,r in a})>1 for a in legal),l),
        scale(sum(max(d for z,d,r in a) for a in legal),l*left)]
    text="fan" if len(targets)==4096 else ''.join(chr(z+48) for row in grid for cell in row for z in cell)
    args=['./test',str(worlds),str(m),str(t),str(n),text,mask,str(left)]
    out=run(args,text=True,capture_output=True,check=True)
    got=list(map(int,out.stdout.splitlines()))
    if got!=expected:raise ValueError((args,expected,got))

r=Random(982734)
for k in range(160):
    n=r.randint(1,10)
    w=n+r.randrange(4)
    m=r.randint(1,15)
    t=r.randint(1,12); left=r.randint(0,t)
    panel=bin(r.randint(1,2**m-1))[2:].zfill(m)
    types=[r.randrange(7) for _ in range(m)]
    grid=[]
    for i in range(n):
        row=[]
        for j,typ in enumerate(types):
            target=r.randrange(2*n)
            price=r.randrange(4) if typ==0 else r.randrange(1,4)
            answer=r.randrange(4) if typ==0 else 0
            if typ==1: target=i; answer=1+(i%3)
            if typ==2: target=i; answer=1+(i//3)
            if typ==3: target=(i+1)%n
            if typ==4: target=0
            if typ==5: answer=i%2+1
            row.append((target,price,answer))
        grid.append(row)
    check(w,n,m,t,left,panel,grid)
check(64,64,64,64,64,'1'*64,[[(i,1,i+1) for a in range(64)] for i in range(64)])
check(64,64,64,64,64,'1'*64,[[(64,1,0) for a in range(64)] for i in range(64)])
check(64,64,64,64,64,'1'*64,[[(64+i*64+a,1,0) for a in range(64)] for i in range(64)])
print('163 exact feature, range, cost, no-cache and action-remap checks passed')
