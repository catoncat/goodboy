"""Four-crate rail. Run from the repository root with a driver and optional memory."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import permutations
from pathlib import Path
import argparse
import heapq
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
COMMANDS = [name+str(i) for name in ('ask balance-','do swap-','do settle-') for i in range(3)]
INFINITY = 10**6


def move(row,cmd):
    j = cmd%3
    left,right = row[j:j+2]
    if cmd<3:
        return ('equal' if left==right else 'left' if left>right else 'right'),row
    pair = (right,left) if cmd<6 else tuple(sorted((left,right)))
    return None,row[:j]+pair+row[j+2:]


class Oracle:
    def __init__(self,stock,read_cost,settle_cost):
        self.cost = [read_cost]*3+[1]*3+[settle_cost]*3
        self.target = tuple(sorted(stock))
        self.start = frozenset(permutations(stock))
        # First construct the complete finite graph, ignoring time and order.
        states = [self.start]
        ids = {self.start:0}
        self.edges = []
        incoming = defaultdict(list)
        for i,rows in enumerate(states):
            edges = []
            for cmd in range(9):
                outcomes = defaultdict(set)
                for row in rows:
                    answer,new = move(row,cmd)
                    outcomes[answer].add(new)
                links = {}
                for answer,group in outcomes.items():
                    s = frozenset(group)
                    if s not in ids:
                        ids[s] = len(states)
                        states.append(s)
                    links[answer] = ids[s]
                edges.append(links)
                if cmd>=3:
                    incoming[links[None]].append((i,self.cost[cmd]))
            self.edges.append(edges)
        self.end = ids[frozenset([self.target])]
        # Earliest guaranteed completion at each check cap. Silent transitions
        # are reversed shortest paths. A weighing may seed a node with the
        # worst of its child durations from the previous cap, plus its cost.
        self.layers = []
        while True:
            times = [INFINITY]*len(states)
            times[self.end] = 0
            if self.layers:
                prev = self.layers[-1]
                for i,edges in enumerate(self.edges):
                    for branches in edges[:3]:
                        worst = max(prev[j] for j in branches.values())
                        times[i] = min(times[i],read_cost+worst)
            heap = [(t,i) for i,t in enumerate(times) if t<INFINITY]
            heapq.heapify(heap)
            while heap:
                t,i = heapq.heappop(heap)
                if times[i]!=t:
                    continue
                for parent,cost in incoming[i]:
                    if times[parent]>t+cost:
                        times[parent] = t+cost
                        heapq.heappush(heap,(t+cost,parent))
            if self.layers and times==self.layers[-1]:
                break
            self.layers.append(times)

    def minimum(self,i,left):
        return next((k for k,layer in enumerate(self.layers) if layer[i]<=left),None)

    def script(self,pos,left,order):
        i,answer,log = 0,'',''
        probes = []
        while i!=self.end:
            cap = self.minimum(i,left)
            for cmd in order:
                remaining = cap-int(cmd<3)
                branches = self.edges[i][cmd]
                if remaining>=0 and all(self.layers[remaining][j]+self.cost[cmd]<=left
                                        for j in branches.values()):
                    break
            else:
                raise AssertionError('missing witness')
            left -= self.cost[cmd]
            log += COMMANDS[cmd]+'\n'
            reply,pos = move(pos,cmd)
            i = branches[reply]
            if reply is not None:
                probes.append((answer,log))
                answer += reply+'\n'
        assert left>=0 and pos==self.target
        return answer,log+'done\n',probes


def check(g,memory,plans):
    tasks = [line.split('\t') for line in (HERE/'cases.tsv').read_text().splitlines()]
    assert len(tasks)==len(set(map(tuple,tasks)))==22
    counts = Counter()
    runs = errors = refusals = 0
    cached = lru_cache(None)(Oracle)
    with tempfile.TemporaryDirectory(prefix='crate-rail-') as td:
        app = Path(td)/'controller'
        flags = ['--memory',memory] if memory else []
        subprocess.run([g,'controller',*flags,app,HERE/'model.boy'],check=True,timeout=60)
        def compare(command,stdin,expected,code):
            result = subprocess.run(command,input=stdin,text=True,capture_output=True,timeout=60)
            if (result.stdout,result.returncode)!=(expected,code):
                raise AssertionError((command,stdin,expected,code,result.stdout,result.returncode,result.stderr[:300]))
        for idx,task in enumerate(tasks):
            packed,time,r,s,order = task
            orc = cached(packed[:4],int(r),int(s))
            assert len(packed)==4*len(orc.start)
            assert {tuple(packed[i:i+4]) for i in range(0,len(packed),4)}==orc.start
            assert sorted(order)==list('012345678')
            q = orc.minimum(0,int(time))
            if idx%2:
                assert tasks[idx-1][:-1]==task[:-1] and tasks[idx-1][-1]==order[::-1] and q==prior
            prior = q
            counts[str(q)] += 1
            commands = [[app,*task]]
            if plans:
                src = Path(td)/f'case{idx}.boy'
                exe = src.with_suffix('')
                plan = [g,'plan',*flags,src,HERE/'model.boy','--',*task]
                compare(plan,'','',3 if q is None else 0)
                if q is None:
                    assert not src.exists()
                    refusals += 1
                else:
                    assert f'Worst observations {q}, deadline {time}.' in src.read_text()
                    subprocess.run([g,'release',exe,src],check=True,timeout=60)
                    commands.append([exe])
            if q is None:
                compare(commands[0],'','',3)
                continue
            probes = set()
            worst = 0
            for pos in sorted(orc.start):
                answers,expected,history = orc.script(pos,int(time),tuple(map(int,order)))
                for command in commands:
                    compare(command,answers,expected,0)
                probes.update(history)
                runs += 1
                worst = max(worst,len(history))
            assert q==worst
            for answers,expected in sorted(probes):
                for command in commands:
                    compare(command,answers,expected,2)
                    compare(command,answers+'unknown\n',expected,2)
                errors += 1
    print('crate rail:',len(tasks),'cases, minimum worst checks',dict(sorted(counts.items())))
    print('controller:',runs,'complete replays,',errors,'EOF and',errors,'invalid-reply checks')
    if plans:
        print('standalone plans:',len(tasks)-refusals,'compiled,',refusals,'refused without output,',
              runs,'complete replays,',errors,'EOF and',errors,'invalid-reply checks')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('tool',type=Path)
    p.add_argument('memory',type=Path,nargs='?')
    p.add_argument('--plans',action='store_true',help='also generate, compile and verify all independent plans')
    args = p.parse_args()
    check(args.tool.resolve(),args.memory,args.plans)
