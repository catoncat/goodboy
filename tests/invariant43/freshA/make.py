"""Independent camera-head task constructor. Run with python3 -B make.py."""
from collections import deque
from pathlib import Path
from random import Random

HERE=Path(__file__).resolve().parent

def motor(r,n,pan):
    # Circular detents for pan, bounded detents for tilt.
    kind=r.randrange(10)
    step=r.choice([-2,-1,1,2])
    preset=r.randrange(n)
    if kind<5:
        return [(i+step)%n if pan else min(n-1,max(i+step,0)) for i in range(n)]
    if kind==5:
        return list(range(n))
    if kind==6:
        return [preset]*n
    if kind==7:
        return [i+int(i<preset)-int(i>preset) for i in range(n)]
    if kind==8:
        return [i-(i%2) for i in range(n)]
    return [max(i,preset) if step>0 else min(i,preset) for i in range(n)]


def follow(moves,length,r):
    image=list(range(len(moves[0])))
    for _ in range(length):
        op=r.choice(moves)
        image=[op[i] for i in image]
    return image


def encode(moves,require,r):
    n=len(require)
    label=r.sample(range(n),n)
    def convert(row):
        dst=[n]*n
        for i,v in enumerate(row):
            if v!=n:dst[label[i]]=label[v]
        return dst
    return ' '.join(map(str,[n,len(moves)]+sum([convert(z) for z in moves],[])+convert(require)))


def propose(index,attempt):
    r=Random(35000000+index*10000+attempt)
    p=r.randrange(5,9)
    t=r.randrange(4,7)
    m=r.randrange(3,7)
    pan,tilt=[],[]
    while len(pan)<m:
        a=motor(r,p,True)
        b=motor(r,t,False)
        if (a,b) in zip(pan,tilt) or (a==list(range(p)) and b==list(range(t))):
            continue
        pan.append(a)
        tilt.append(b)
    count=p*t
    negative=index%4==3
    if negative:
        a=follow(pan,r.randint(3,9),r)
        b=follow(tilt,r.randint(3,9),r)
    else:
        source=Random(r.randrange(2**31))
        size=r.randint(5,12)
        keys=[source.randrange(m) for _ in range(size)]
        a=list(range(p));b=list(range(t))
        for k in keys:
            a=[pan[k][i] for i in a]
            b=[tilt[k][j] for j in b]
    wanted=r.sample(range(count), count if index%5==0 else r.randint(count//4,3*count//4))
    full=[count]*count
    sparse=[p+t]*(p+t)
    for q in wanted:
        x,y=divmod(q,t)
        full[q]=a[x]*t+b[y]
        sparse[x]=a[x]
        sparse[p+y]=p+b[y]
    square=[[u*t+v for u in pan[k] for v in tilt[k]] for k in range(m)]
    separate=[pan[k]+[p+v for v in tilt[k]] for k in range(m)]
    return encode(square,full,r), encode(separate,sparse,r)


def reference(text,limit=18000):
    n,m,*data=map(int,text.split())
    wanted=[(i,x) for i,x in enumerate(data[-n:]) if x<n]
    moves=[bytes(data[i:i+n]).ljust(256,b'\0') for i in range(0,n*m,n)]
    identity=bytes(range(n))
    queue=deque([(identity,'')]); seen={identity}
    while queue:
        state,word=queue.popleft()
        if all(state[i]==v for i,v in wanted):
            return word or '_',len(seen)
        if len(word)==16:
            return '?',len(seen)
        for k,move in enumerate(moves):
            nxt=state.translate(move)
            if nxt not in seen:
                seen.add(nxt)
                if len(seen)>=limit:
                    return '?',len(seen)
                queue.append((nxt,word+chr(k+97)))
    return '-',len(seen)


def choose(index):
    # First predetermined candidate per bucket that meets only independent size bounds.
    minimum=(200,650,1500,180)[index%4]
    for attempt in range(2000):
        full,split=propose(index,attempt)
        word,cost=reference(full)
        if word=='?' or (word=='-')!=(index%4==3) or cost<minimum:
            continue
        if word!='-' and not (4<=len(word)<=12):
            continue
        assert reference(split)==(word,cost)
        return full,split,word,cost,attempt
    raise ValueError(index)


def main():
    rows=[choose(i) for i in range(24)]
    for col,name in enumerate(['cases.txt','pairs.txt','answers.txt']):
        (HERE/name).write_text(''.join(row[col]+'\n' for row in rows),encoding='ascii')
    print('generated',len(rows),'pairs')


if __name__=='__main__':
    main()
