"""Scripted preparation of the two independently represented shuttle tests."""
from collections import defaultdict, deque
from itertools import combinations
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parent


def pack(moves,wanted,r):
    n=len(wanted)
    label=r.sample(range(n),n)
    def encode(row):
        dst=[n]*n
        for i,v in enumerate(row):
            if v!=n:
                dst[label[i]]=label[v]
        return dst
    return ' '.join(map(str,[n,len(moves)]+sum([encode(m) for m in moves],[])+encode(wanted)))


def recoverable(moves,reading,wanted):
    initial=frozenset(reading)
    queue=[initial]
    seen={initial}
    for state in queue:
        if state=={wanted}:
            return True
        for row in moves:
            out=frozenset(row[p] for p in state)
            if out not in seen:
                queue.append(out)
                seen.add(out)
    return False


def draw(index,attempt):
    r=Random(3110000+10000*index+attempt)
    n=r.randrange(8,11)
    m=r.randrange(3,7)
    moves=[]
    while len(moves)<m:
        # Each operation sets all switches to one routing preset.
        # Some platforms have no outgoing link for that button.
        exits=r.sample(range(n),r.randrange(n//2,n))
        route=[i if r.randrange(6)==0 else r.choice(exits) for i in range(n)]
        if 3<=len(set(route))<n and route not in moves:
            moves.append(route)
    desired=list(range(n))
    for _ in range(r.randrange(5,12)):
        op=r.choice(moves)
        desired=[op[i] for i in desired]
    groups=defaultdict(list)
    for i,value in enumerate(desired):
        groups[value].append(i)
    if len(groups)<2:
        return
    readings=[]
    for endpoint,sources in groups.items():
        r.shuffle(sources)
        while len(sources)>=2:
            observation=tuple(sorted([sources.pop(),sources.pop()]))
            readings.append((observation,endpoint))
        if sources:
            readings.append((tuple(sources),endpoint))
    if sum(len(s)==2 for s,_ in readings)<2:
        return
    # Some scanner codes have no instruction on the work order.
    if index%3!=0:
        r.shuffle(readings)
        readings=readings[:r.randint(3,len(readings))]
    if sum(len(s)==2 for s,_ in readings)<2:
        return
    if index%4==3:
        # Try a different destination for a specific ambiguous reading.
        i=r.choice([j for j,(s,v) in enumerate(readings) if len(s)==2])
        s,v=readings[i]
        candidates=[k for k in range(n) if k!=v and recoverable(moves,s,k)]
        if not candidates:
            return
        readings[i]=(s,r.choice(candidates))
    if len({v for s,v in readings})<2:
        return
    goals=[n]*n
    for obs,dest in readings:
        for pos in obs:
            assert goals[pos]==n
            goals[pos]=dest
    yield pack(moves,goals,r)
    # Another implementation keeps *sets* of size 1 or 2 as the states.
    states=[(i,) for i in range(n)]+list(combinations(range(n),2))
    ids={s:i for i,s in enumerate(states)}
    alt=[]
    for row in moves:
        alt.append([ids[tuple(sorted({row[i] for i in s}))] for s in states])
    requirements=[len(states)]*len(states)
    for obs,dest in readings:
        requirements[ids[obs]]=ids[(dest,)]
    yield pack(alt,requirements,r)


def oracle(line):
    n,m,*table=map(int,line.split())
    needed=[(i,t) for i,t in enumerate(table[-n:]) if t!=n]
    letters=[bytes(table[j*n:j*n+n]).ljust(256,b'\0') for j in range(m)]
    root=bytes(range(n))
    if all(i==t for i,t in needed):
        return '_',1
    frontier=deque([(root,'')])
    found={root}
    while frontier:
        state,prefix=frontier.popleft()
        if len(prefix)==16:
            return '?',len(found)
        for k,l in enumerate(letters):
            q=state.translate(l)
            if q in found:
                continue
            found.add(q)
            word=prefix+chr(k+97)
            if all(q[i]==t for i,t in needed):
                return word,len(found)
            if len(found)>=18000:
                return '?',len(found)
            frontier.append((q,word))
    return '-',len(found)


def select(index):
    minimum=(180,700,1800,350)[index%4]
    for attempt in range(5000):
        versions=draw(index,attempt)
        a=next(versions,None)
        if a is None:
            continue
        word,cost=oracle(a)
        if word=='?' or (word=='-')!=(index%4==3) or not minimum<=cost<18000:
            continue
        if word!='-' and not 4<=len(word)<=12:
            continue
        b=next(versions)
        assert oracle(b)==(word,cost)
        return a,b,word,cost,attempt
    raise RuntimeError(index)


def main():
    data=[select(i) for i in range(24)]
    for j,name in enumerate(['cases.txt','pairs.txt','answers.txt']):
        (ROOT/name).write_text(''.join(row[j]+'\n' for row in data),encoding='ascii')
    print('generated',len(data),'pairs')


if __name__=='__main__':
    main()
