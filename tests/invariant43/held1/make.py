"""Generate a fixed anonymous course. Only the final numeric tables go to the learner."""
from collections import deque
from random import Random

def rotary(r, negative):
    # A fixture presents one cube face to a reader. Orientation is (top, front, right).
    # Signed axes name opposite body faces. The two modes are clear/dark.
    def rx(p):
        a,b,c = p
        return (-b,a,c)
    def ry(p):
        a,b,c = p
        return (-c,b,a)
    def rz(p):
        a,b,c = p
        return (a,c,-b)
    def roll(p, f, repeat):
        for _ in range(repeat):
            p = f(p)
        return p
    orientations = [(1,2,3)]
    for p in orientations:
        for f in (rx,ry,rz):
            q = f(p)
            if q not in orientations:
                orientations.append(q)
    assert len(orientations) == 24
    modes = [(o,b) for o in orientations for b in range(2)]
    turns = r.sample([(f,i) for f in (rx,ry,rz) for i in (1,2,3)],r.randrange(2,5))
    moves = [[modes.index((roll(p,f,i),b)) for p,b in modes] for f,i in turns]
    for _ in range(r.randrange(1,4)):
        mask = set(r.sample([-3,-2,-1,1,2,3],r.randrange(1,5)))
        kind = 'toggle' if negative else r.choice(['toggle','toggle','on','off'])
        row = []
        for p,b in modes:
            new = b
            if p[0] in mask:
                new = int(not b) if kind == 'toggle' else int(kind == 'on')
            row.append(modes.index((p,new)))
        if row not in moves:
            moves.append(row)
    return moves

def grade(r, negative):
    # Quantized camera tone pipeline. Each button is a global function on one pixel.
    n = r.choice([12,16,20,24,28,32,40])
    lo,hi = r.randint(1,n//3), r.randint(1,n//3)
    b, q = r.randint(2,5), r.randint(2,5)
    mid = r.randint(n//3,2*n//3)
    ops = [lambda x:x+lo,lambda x:x-hi,lambda x:n-1-x,lambda x:x*b//(b-1),
           lambda x:x*(b-1)//b,lambda x:mid+(x-mid)*3//2,lambda x:x//q*q,
           lambda x:(x*x+(n-1)//2)//(n-1),lambda x:max(lo,min(n-1-hi,x)),
           lambda x:mid+(x-mid)*2//3]
    moves = []
    for f in r.sample(ops,r.randrange(3,8)):
        row = [max(0,min(n-1,f(x))) for x in range(n)]
        if row not in moves:
            moves.append(row)
    return moves

def propose(family, index, attempt):
    r = Random(813700000 + family*10000000 + index*10000 + attempt)
    negative = index%5 == 4
    rows = (rotary,grade)[family](r,negative)
    n = len(rows[0])
    r.shuffle(rows)
    goal = list(range(n))
    for _ in range(r.randrange(5,12)):
        row = r.choice(rows)
        goal = [row[x] for x in goal]
    known = sorted(r.sample(range(n),r.randint(n//3,n))) if index%3 else list(range(n))
    if negative:
        if family == 0:
            i = r.choice(known)
            goal[i] ^= 1
        else:
            # A non-monotone calibration request is unreachable using this operator bank.
            a,b,c = sorted(r.sample(known,3))
            goal[a],goal[b],goal[c] = r.randrange(n//2),n-1,r.randrange(n//2)
    labels = r.sample(range(n),n)
    def rename(row):
        out = [n]*n
        for i,j in enumerate(row):
            if j != n:
                out[labels[i]] = labels[j]
        return out
    for i in set(range(n))-set(known):
        goal[i] = n
    rows = [rename(row) for row in rows]
    return rows,rename(goal)

def size(rows,goal,maximum):
    n = len(goal)
    wanted = [(i,v) for i,v in enumerate(goal) if v!=n]
    start = bytes(range(n))
    moves = [bytes(row).ljust(256,b"\0") for row in rows]
    todo = deque([(start,0)])
    seen = {start}
    if all(i==v for i,v in wanted):
        return 0,1
    while todo:
        state,d = todo.popleft()
        if d>=16:
            return None,len(seen)
        for table in moves:
            nxt = state.translate(table)
            if nxt not in seen:
                seen.add(nxt)
                if all(nxt[i]==v for i,v in wanted):
                    return d+1,len(seen)
                if len(seen)>=maximum:
                    return None,len(seen)
                todo.append((nxt,d+1))
    return -1,len(seen)

def choose(family,index):
    negative = index%5 == 4
    lower = (120 if negative else [100,350,800,1600][index%5])
    for attempt in range(1000):
        rows,goal = propose(family,index,attempt)
        length,work = size(rows,goal,14000)
        if length is None or (length == -1)!=negative or work<lower:
            continue
        return rows,goal,attempt,length,work
    raise RuntimeError((family,index))

def serialize(rows,goal):
    return ' '.join(map(str,[len(goal),len(rows)] + sum(rows,[]) + goal))

if __name__=='__main__':
    for family in range(2):
        for index in range(20):
            print(serialize(*choose(family,index)[:2]))
