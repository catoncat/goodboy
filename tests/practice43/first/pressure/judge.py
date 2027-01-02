"""Independent oracle and transcript checker for lost carts. Standard library only."""
import collections
import functools
import heapq
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MOVES = {'N': (-1,0), 'E':(0,1), 'S':(1,0), 'W':(0,-1)}
WORDS = {'N':'north', 'E':'east', 'S':'south', 'W':'west', 'R':'range'}


class Oracle:
    def __init__(self, task):
        self.limit = int(task[:2])
        self.order = task[2:7]
        assert len(task)==33 and sorted(self.order)==sorted(WORDS)
        self.home = divmod(ord(task[7])-ord('A'),5)
        floor = dict((divmod(i,5),ch) for i,ch in enumerate(task[8:]))
        assert set(floor.values()) <= set("Xo.")
        free = {p for p in floor if floor[p]!='X'}
        self.start = frozenset(p for p in floor if floor[p]=='o')
        assert self.start and self.home in free
        self.next = {}
        self.echo = {}
        for x,y in free:
            point=(x,y)
            adjacent = {}
            for act, (dx,dy) in MOVES.items():
                proposed=(x+dx,y+dy)
                if proposed in free:
                    adjacent[act]=proposed
                self.next[point,act]=adjacent.get(act,point)
            self.echo[point]=str(4-len(adjacent))
        @functools.lru_cache(None)
        def drives(s):
            return {a:frozenset(self.next[p,a] for p in s) for a in MOVES}
        @functools.lru_cache(None)
        def readings(s):
            return {v:frozenset(p for p in s if self.echo[p]==v) for v in {self.echo[p] for p in s}}
        self.drives=drives
        self.readings=readings

        # Enumerate belief sets reachable within the deadline. Ignore
        # uninformative readings in the shortest-time problem.
        nodes=[self.start]
        ids={self.start:0}
        arc=collections.defaultdict(set)
        split={}
        distance=[0]
        for i,s in enumerate(nodes):
            if distance[i]>=self.limit or s=={self.home}:
                continue
            choices=drives(s)
            groups=readings(s)
            for nxt in list(choices.values())+list(groups.values()):
                if nxt not in ids:
                    ids[nxt]=len(nodes)
                    nodes.append(nxt)
                    distance.append(distance[i]+1)
            for nxt in choices.values():
                arc[ids[nxt]].add(i)
            if len(groups)>1:
                split[i]=[ids[g] for g in groups.values()]

        # For each allowed reading count, find the shortest worst-case
        # remaining time by a reverse multi-source Dijkstra. A useful reading
        # consumes one count; score its replies in the preceding layer.
        inf=10**6
        target=ids.get(frozenset({self.home}))
        layers=[]
        def duration(s,scans):
            while len(layers)<=scans:
                times=[inf]*len(nodes)
                if target is not None:
                    times[target]=0
                if layers:
                    old=layers[-1]
                    for i,children in split.items():
                        times[i]=1+max(old[j] for j in children)
                heap=[(t,i) for i,t in enumerate(times) if t<=self.limit]
                heapq.heapify(heap)
                while heap:
                    t,i=heapq.heappop(heap)
                    if t!=times[i]:
                        continue
                    for before in arc.get(i,()):
                        if t+1<times[before]:
                            times[before]=t+1
                            heapq.heappush(heap,(t+1,before))
                layers.append(times)
            return min(inf,layers[scans][ids[s]])
        self.duration=duration

    def minimum(self, s, left):
        # After |s|-1 informative readings, at most one possibility is left.
        return next((q for q in range(len(s)) if self.duration(s,q)<=left),None)

    def first(self,s,left):
        q=self.minimum(s,left)
        assert q is not None
        for a in self.order:
            if a=='R':
                if q and all(self.duration(g,q-1)<left for g in self.readings(s).values()):
                    return a
            elif self.duration(self.drives(s)[a],q)<left:
                return a
        raise AssertionError('oracle did not find a move')

    def script(self,pos):
        s=self.start
        left=self.limit
        transcript=[]
        answers=[]
        while s!={self.home}:
            a=self.first(s,left)
            if a=='R':
                transcript.append('ask range')
                reply=self.echo[pos]
                answers.append(reply)
                s=self.readings(s)[reply]
            else:
                transcript.append('do '+WORDS[a])
                pos=self.next[pos,a]
                s=self.drives(s)[a]
            left-=1
            assert left>=0 and pos in s
        return answers,transcript+['done']


def check():
    import argparse
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--goodboy',default=os.environ.get('GOODBOY','build/goodboy'))
    arg.add_argument('--solver',help='prebuilt solver printing a .boy program for a single task')
    options=arg.parse_args()
    tool=Path(options.goodboy).resolve()
    library=tool.with_name('action.boy')
    source=HERE/'model.boy'
    cases=(HERE/'cases.tsv').read_text().splitlines()
    assert len(cases)==len(set(cases))==45
    counts=collections.Counter()
    runs=0
    with tempfile.TemporaryDirectory(prefix='lost-carts-') as td:
        d=Path(td)
        def call(*args,answers=(),codes=(0,)):
            p=subprocess.run(args,input=''.join(a+'\n' for a in answers),text=True,
                             capture_output=True,timeout=20)
            if p.returncode not in codes:
                raise AssertionError((args,p.returncode,p.stderr))
            return p
        if options.solver:
            solver=Path(options.solver).resolve()
        else:
            solver=d/'solver'
            shape=d/'shape.boy'
            shape.write_text(call(tool.with_name('goodboy-cc'),'--action-shape',library,source).stdout)
            call(tool,'release',solver,library,shape,source)
        bodies=[]
        dispatch=[]
        tests=[]
        for k,task in enumerate(cases):
            o=Oracle(task)
            q=o.minimum(o.start,o.limit)
            counts[str(q)]+=1
            product=call(solver,task,codes=(0,3))
            assert (product.returncode==3)==(q is None), (k,task,q,product.returncode)
            if q is None:
                assert not product.stdout,(k,task)
                continue
            assert f'Worst observations {q},' in product.stdout, (k,task,q,product.stdout)
            scripts=[o.script(p) for p in sorted(o.start)]
            assert max(len(a) for a,t in scripts)==q
            tests.append((k,task,scripts))
            bodies.append(product.stdout.replace('fn main()',f'fn cart{k}()',1))
            dispatch.append(f'if k=={k} {{ return cart{k}(); }}')
        # Preserve every emitted function body. The dispatcher selects the
        # task only; no compiled program is told the actual starting square.
        bundle=d/'bundle.boy'
        bundle.write_text('\n'.join(bodies+['fn main() -> int { let k=parse(arg(0u));']+dispatch+['return 1; }']))
        call(tool,'release',d/'run',bundle)
        for k,task,scripts in tests:
            for answers,expected in scripts:
                result=call(d/'run',str(k),answers=answers)
                assert result.stdout.splitlines()==expected,(k,task,expected,result.stdout)
                runs+=1
    print('cases',len(cases),'minimum worst observations',dict(sorted(counts.items())))
    print('verified all actions and responses in',runs,'successful replays')


if __name__=='__main__':
    check()
