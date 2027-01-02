"""Public examples only. The independent judge uses different worlds."""
import random, pickle, time
from collections import deque
def step(w,s,a):
    v=list(s)
    if w==0:
        if a==0:v=v[1:]+v[:1]
        else:v[a-1]=(v[a-1]+a)%7
    elif w==1:
        v[a],v[a+1]=v[a+1],(v[a]+1)%7
    elif w==2:
        v[(a+2)%6]=(s[a]+s[(a+2)%6])%7
        v[a]=(a+s[a]*s[5])%7
    else:
        if s[(a+3)%6]<3:v[a]=(s[a]+2)%7
        else:v[a],v[5]=s[5],s[a]
    return tuple(v)
def bfs(memory,probe,start,goal,limit):
    queue=deque([(start,[])]);seen={start}
    if start==goal:return []
    while queue and limit:
        s,path=queue.popleft()
        for a in range(5):
            if not limit:break
            t=probe(s,a);limit-=1
            if t==goal:return path+[a]
            if t not in seen and len(path)<15:seen.add(t);queue.append((t,path+[a]))
def run(agent,w,mode):
    rng=random.Random(344+w)
    def probe(s,a):
        nonlocal left,used
        assert type(s)==tuple and len(s)==6 and all(type(k)==int and 0<=k<7 for k in s)
        assert type(a)==int and 0<=a<5 and left>0
        left-=1;used+=1
        return step(w,s,a)
    solved=used=0;left=256;t=time.process_time()
    m=agent.discover(probe,left) if mode=='learn' else None
    buf=pickle.dumps(m);assert len(buf)<=131072
    for j in range(24):
        start=goal=tuple(rng.randrange(7) for _ in range(6))
        for _ in range(5+j%6):goal=step(w,goal,rng.randrange(5))
        left=384 if mode=='learn' else 395
        path=(bfs if mode=='bfs' else agent.solve)(pickle.loads(buf),probe,start,goal,left)
        if path is not None:
            assert len(path)<=16
            for a in path:
                assert type(a)==int and 0<=a<5
                start=step(w,start,a)
            solved+=start==goal
    print(w,mode,solved,used,len(buf),round(time.process_time()-t,4))
if __name__=='__main__':
    import agent
    for w in range(4):
        for mode in ('bfs','empty','learn'):run(agent,w,mode)
