"""A checker with a strict interface: return None or a shortest mismatch."""
from collections import deque
from learn import MASK,BUDGET,Limit
class Check:
    def __init__(self,k,start,step,feedback=True):
        self.k=k
        self.start=start
        self.step=step
        self.feedback=feedback
        self.archive=[]
    def __call__(self,machine):
        initial=(self.start,0)
        prev={initial:None}
        q=deque([initial])
        record=dict(edges=0,expanded=0)
        self.archive.append(record)
        while q:
            key=q.popleft()
            record['expanded']+=1
            s,i=key
            for c in range(self.k):
                nxt,cost=self.step(s,c)
                j,value=machine[i][c]
                record['edges']+=1
                if cost&MASK!=value:
                    suffix=[c]
                    while prev[key]!=None:
                        key,letter=prev[key]
                        suffix.append(letter)
                    record['length']=len(suffix)
                    return tuple(reversed(suffix)) if self.feedback else False
                pair=nxt,j
                if pair not in prev:
                    if len(prev)>=BUDGET['products']: raise Limit('products')
                    prev[pair]=key,c
                    q.append(pair)
        record['complete']=True
        return None
