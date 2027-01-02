from collections import deque
def solve(memory,probe,start,goal,limit):
    if start==goal:return []
    todo=deque([(start,[])]);seen={start}
    while todo:
        s,path=todo.popleft()
        for k in range(5):
            if not limit:return None
            t=probe(s,k);limit-=1
            if t==goal:return path+[k]
            if t not in seen and len(path)<15:seen.add(t);todo.append((t,path+[k]))
