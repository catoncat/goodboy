"""Exact paired tasks for an immediate and a one-operation-buffered print driver."""
from pathlib import Path
from random import Random
from collections import deque

ROOT = Path(__file__).resolve().parent


def build(seed, negative):
    r = Random(937001 + seed * 997 + int(negative))
    k = r.choice([3,4] if negative else [3,4,5])
    q = r.choice([5,6] if negative else list(range(7, min(12, 48//(k+1))+1)))
    # Button zero commits the palette. The other tools update ink indices.
    tools = [list(range(q)), [(x+1)%q for x in range(q)]]
    for j in range(2,k+1):
        a,b = r.sample(range(q),2)
        rule = list(range(q))
        if j==2:
            rule[a],rule[b] = b,a
        elif negative:
            rule = [(a-x)%q for x in range(q)]
        elif j==3:
            rule[a] = b
        else:
            rule = r.sample(range(q),q)
        tools.append(rule)
    # A client specifies only colours present in the source image.
    inks = r.sample(range(q),r.randint(max(4,q//2),q))
    final = list(range(q))
    for _ in range(r.randint(7,11)):
        command = r.choice(tools[1:])
        final = [command[p] for p in final]
    if negative:
        final[inks[1]] = final[inks[0]]
    order = r.sample(range(k+1),k+1)

    def machine(buffered):
        width = k+1 if buffered else 2
        n = q*width
        labels = r.sample(range(n),n)
        def index(c,p):
            return labels[c*width + p]
        goal = [n]*n
        for ink in inks:
            goal[index(ink,0)] = index(final[ink],0)
        rows = [[n]*n for _ in tools]
        for c in range(q):
            for p in range(width):
                for cmd,tool in enumerate(tools):
                    if buffered:
                        # Finish exactly the old queued instruction and latch cmd.
                        nxt = index(tools[p][c],cmd)
                    else:
                        # The new colour takes effect now, with a pending flag.
                        nxt = index(tool[c],int(cmd!=0))
                    rows[cmd][index(c,p)] = nxt
        return (index, rows, goal, ' '.join(map(str,[n,k+1]+sum([rows[a] for a in order],[])+goal)))

    eager, lazy = machine(False), machine(True)
    e, E, ge, left = eager
    b, B, gb, right = lazy
    # Project the queued operation to its eventual ink index. Validate on
    # every actual encoded transition, including repeated and empty commits.
    project = {b(c,p):e(tools[p][c],int(p!=0)) for c in range(q) for p in range(k+1)}
    for t in range(k+1):
        for i,y in project.items():
            assert project[B[t][i]] == E[t][y]
    for source in inks:
        assert project[b(source,0)] == e(source,0)
        assert {i for i,v in project.items() if v == ge[e(source,0)]} == {gb[b(source,0)]}
    assert 8 <= len(ge) <= 48 and 8 <= len(gb) <= 48
    return left,right


def solve(line):
    # Exhaust the reachable tuples over the declared inputs only. No prior
    # knowledge of the driver representation is available to this routine.
    n,m,*data = map(int,line.split())
    moves = [bytes(data[i*n:i*n+n]).ljust(256,b'\0') for i in range(m)]
    goal = data[-n:]
    initial = bytes(i for i,v in enumerate(goal) if v<n)
    desired = bytes(goal[i] for i in initial)
    if initial==desired:
        return '_'
    known = {initial}
    todo = deque([(initial,'')])
    while todo:
        q,word = todo.popleft()
        for i,t in enumerate(moves):
            nxt = q.translate(t)
            if nxt==desired:
                return word+chr(97+i)
            if nxt not in known:
                known.add(nxt)
                assert len(known)<=60_000
                todo.append((nxt,word+chr(97+i)))
    return '-'


SERIALS = [(n,False) for n in (1,4,9,10,11,12,21,22,23,24,30,32,34,37,41,42,43,45,49,53)]
for i in range(4):
    SERIALS.insert(6*i+5, (i,True))
if __name__=='__main__':
    if not __debug__:
        raise SystemExit('enable assertions')
    originals,pairs,answers = [],[],[]
    for n,negative in SERIALS:
        x,y = build(n,negative)
        ans = solve(x)
        assert ans==solve(y) and (ans=='-')==negative
        originals.append(x)
        pairs.append(y)
        answers.append(ans)
    assert 2*len(SERIALS)==len(set(originals+pairs))==48
    for name,rows in [('cases',originals),('pairs',pairs),('answers',answers)]:
        (ROOT/(name+'.txt')).write_text(''.join(row+'\n' for row in rows))
