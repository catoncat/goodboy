"""Find and prove a conjunction certificate from two plain action tables."""
import argparse
import json
from pathlib import Path
from collections import deque
from itertools import combinations

class Exhausted(Exception):
    pass


def parse(text):
    n, m, *v = map(int, text.split())
    if not (2 <= n <= 64 and 2 <= m <= 12 and len(v)==n*(m+1)):
        raise ValueError('invalid dimensions')
    if any(not 0<=x<n for x in v[:-n]) or any(not 0<=x<=n for x in v[-n:]):
        raise ValueError('invalid table')
    actions = [v[i:i+n] for i in range(0,m*n,n)]
    tests = [(i,j) for i,j in enumerate(v[-n:]) if j<n]
    return n,actions,tests


class Certificate:
    def __init__(self,a,b,cap):
        na,moves,left = parse(a)
        nb,ops,right = parse(b)
        if len(moves)!=len(ops):
            raise ValueError('action mismatch')
        self.limit=cap
        self.cost=0
        self.charge(na+nb)
        self.edges=[bytes(m+[na+x for x in n]).ljust(256,b'\0') for m,n in zip(moves,ops)]
        self.left=left
        self.right=[(na+i,na+j) for i,j in right]
        self.record=[]

    def charge(self,n):
        if self.cost+n>self.limit:
            raise Exhausted
        self.cost+=n

    def implies(self,given,need):
        # Is there any word under which all given requirements pass
        # while the requested one fails? Include the empty word.
        nodes=[*given,need]
        start=bytes(v[0] for v in nodes)
        target=bytes(v[1] for v in given)
        wanted=need[1]
        self.charge(1)
        queue=deque([start])
        visited={start}
        while queue:
            s=queue.popleft()
            if s[-1]!=wanted and s.startswith(target):
                return False
            for move in self.edges:
                nxt=s.translate(move)
                if nxt not in visited:
                    self.charge(1)
                    visited.add(nxt)
                    queue.append(nxt)
        return True

    def find(self):
        covered=set()
        for j,need in enumerate(self.right):
            weaker=[i for i,test in enumerate(self.left) if self.implies([need],test)]
            covered.update(weaker)
            for width in (0,1,2):
                found=next((ids for ids in combinations(weaker,width)
                            if self.implies([self.left[i] for i in ids],need)),None)
                if found is not None:
                    break
            if found is None:
                return '?'
            self.record.append((j,weaker,found))
        return '=' if len(covered)==len(self.left) else '?'


def discover(a,b,cap=60000):
    swap = parse(a)[0] > parse(b)[0]
    if swap:
        a,b = b,a
    if parse(a)[0] + parse(b)[0] > cap:
        return None, 0
    search = Certificate(a,b,cap)
    try:
        if search.find() != '=':
            return None, search.cost
    except Exhausted:
        return None, search.cost
    forward = [None]*len(search.left)
    backward = []
    for j,weaker,found in search.record:
        for i in weaker:
            if forward[i] is None:
                forward[i]=j
        backward.append(list(found))
    return dict(swap=swap,forward=forward,backward=backward),search.cost


def replay(a,b,proof,cap=60000):
    """Verify only the claimed implications. No re-use of discovery graphs."""
    if type(proof.get('swap')) is not bool:
        raise ValueError('missing orientation')
    if proof['swap']:
        a,b=b,a
    na,la,lc=parse(a)
    nb,ra,rc=parse(b)
    if len(la)!=len(ra):
        raise ValueError('action mismatch')
    f,g=proof['forward'],proof['backward']
    if len(f)!=len(lc) or len(g)!=len(rc):
        raise ValueError('incomplete cover')
    cost=na+nb
    if cost>cap:
        raise Exhausted
    def check(antecedents, conclusion):
        nonlocal cost
        claims=[*antecedents,conclusion]
        init=tuple(test[0] for moves,test in claims)
        target=tuple(test[1] for moves,test in claims)
        pending=[init]
        seen={init}
        if cost==cap:
            raise Exhausted
        cost+=1
        while pending:
            state=pending.pop()
            if state[:-1]==target[:-1] and state[-1]!=target[-1]:
                raise ValueError('invalid implication')
            for letter in range(len(la)):
                child=tuple(moves[letter][x] for x,(moves,_) in zip(state,claims))
                if child not in seen:
                    if cost==cap:
                        raise Exhausted
                    cost+=1
                    seen.add(child)
                    pending.append(child)
    for need,j in zip(lc,f):
        if type(j) is not int or not 0<=j<len(rc):
            raise ValueError('bad single antecedent')
        check([(ra,rc[j])],(la,need))
    for need,ids in zip(rc,g):
        if not isinstance(ids,list) or len(ids)>2 or any(
            type(i) is not int or not 0<=i<len(lc) for i in ids):
            raise ValueError('bad joint antecedent')
        check([(la,lc[i]) for i in ids],(ra,need))
    return cost


def run(root,save=None,verify=None):
    proofs={} if verify is None else json.loads(verify.read_text())
    print('group,id,equal,discovery,replay,total,swapped,zero,one,two')
    cap=60000
    for family in ('finalA','finalB','freshA'):
        folder=root/'tests/invariant43'/family
        a,b=[(folder/(name+'.txt')).read_text().splitlines() for name in ['cases','pairs']]
        if len(a)!=len(b):
            raise ValueError('incomplete pairs')
        for i,(x,y) in enumerate(zip(a,b),1):
            name=f'{family}/{i}'
            if verify is None:
                proof,cost=discover(x,y,cap)
                if proof is None:
                    print(f'{family},{i},?,{cost},0,{cost},,,,')
                    continue
            else:
                proof,cost=proofs[name],0
            try:
                second=replay(x,y,proof,cap-cost)
            except Exhausted:
                print(f'{family},{i},?,{cost},{cap-cost},{cap},,,,')
                continue
            proofs[name]=proof
            sizes=[len(ids) for ids in proof['backward']]
            print(family,i,'=',cost,second,cost+second,int(proof['swap']),
                  *(sizes.count(k) for k in range(3)),sep=',')
    if save is not None:
        save.write_text(json.dumps(proofs,sort_keys=True,separators=(',',':'))+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--save',type=Path)
    modes.add_argument('--verify',type=Path)
    run(**vars(p.parse_args()))
