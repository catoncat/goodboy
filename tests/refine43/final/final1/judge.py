"""Independent relay oracle for a Goodboy controller. Run judge.py TOOL [MEMORY]."""
import argparse
from collections import Counter,defaultdict
from functools import lru_cache
from itertools import permutations
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
AIR = {0:'0',1:'1',2:'2',3:'3',8:'01'}
WORDS = (['do relay-'+str(i) for i in range(4)] +
         ['ask lookup-'+str(i) for i in range(4)] + ['do dual-01'])


def transmit(line,op):
    # Simultaneous transmission can never carry a notice two links in a slot.
    return line[1:] if line and line[0] in AIR[op] else line


class Oracle:
    def __init__(self,dual,lookup):
        self.cost = [1]*4+[lookup]*4+[dual]
        @lru_cache(None)
        def silent(lines):
            # A silent schedule is a common supersequence of the remaining
            # channel words, with an optional one-position wildcard for 0/1.
            if not lines:
                return 0
            best=10**5
            for op in AIR:
                shorter = frozenset(transmit(line,op) for line in lines)-{''}
                if shorter!=lines:
                    best=min(best,self.cost[op]+silent(shorter))
            return best

        @lru_cache(None)
        def duration(rows,cap):
            # Lookups read routing records independent of all broadcasts.
            # Move all lookups before the broadcasts on each path: store
            # scheduled transmissions, then play them in the same order.
            best=silent(frozenset(line for original,line in rows)-{''})
            if cap:
                for op in range(4,8):
                    groups = self.step(rows,op)
                    if len(groups)>1:
                        best=min(best,lookup+max(duration(g,cap-1) for g in groups.values()))
            return best
        self.duration=duration

    @staticmethod
    def step(rows,op):
        if op in AIR:
            return {None:tuple((original,transmit(line,op)) for original,line in rows)}
        by=defaultdict(list)
        for original,line in rows:
            by[original[op-4]].append((original,line))
        return {answer:tuple(group) for answer,group in by.items()}

    def minimum(self,rows,left):
        # Three distinct records determine the fourth.
        return next((q for q in range(4) if self.duration(rows,q)<=left),None)

    def plan(self,rows,left,order,answers,log,probes,outputs):
        if all(not line for _,line in rows):
            outputs.extend((answers,log+'done\n') for _ in rows)
            return
        cap=self.minimum(rows,left)
        for op in order:
            remaining=cap-int(op not in AIR)
            after=left-self.cost[op]
            children=self.step(rows,op)
            if remaining>=0 and all(self.duration(g,remaining)<=after for g in children.values()):
                break
        else:
            raise AssertionError('no move preserves the guaranteed completion time')
        log+=WORDS[op]+'\n'
        if op not in AIR:
            probes.append((answers,log))
        for answer,g in children.items():
            inputs=answers if answer is None else answers+answer+'\n'
            self.plan(g,after,order,inputs,log,probes,outputs)


def check(tool,memory):
    tasks=[line.split('\t') for line in (HERE/'cases.tsv').read_text().splitlines()]
    assert len(tasks)==len(set(map(tuple,tasks)))==16
    counts=Counter()
    make=lru_cache(None)(Oracle)
    played=errors=0
    with tempfile.TemporaryDirectory(prefix='gb-relay-') as td:
        app=Path(td)/'controller'
        flags=['--memory',memory] if memory else []
        subprocess.run([tool,'controller',*flags,app,HERE/'model.boy'],check=True,timeout=60)
        def compare(task,answers,expected,code):
            p=subprocess.run([app,*task],input=answers,text=True,capture_output=True,timeout=15)
            if (p.returncode,p.stdout)!=(code,expected):
                raise AssertionError((task,answers,code,expected,p.returncode,p.stdout,p.stderr[:200]))
        for i,task in enumerate(tasks):
            deadline,dual,lookup,buttons,first=task
            assert sorted(buttons)==list('012345678')
            rows=tuple((''.join(p),''.join(p)) for p in permutations('0123')
                       if first=='all' or p[0] in first)
            oracle=make(int(dual),int(lookup))
            q=oracle.minimum(rows,int(deadline))
            if i%2:
                assert task[:3]+task[4:]==tasks[i-1][:3]+tasks[i-1][4:]
                assert buttons[::-1]==tasks[i-1][3] and q==prior
            prior=q
            counts[str(q)]+=1
            if q is None:
                compare(task,'','',3)
                continue
            probes,outputs=[],[]
            oracle.plan(rows,int(deadline),tuple(map(int,buttons)),'','',probes,outputs)
            assert len(outputs)==len(rows) and max(s.count('\n') for s,_ in outputs)==q
            for answers,expected in outputs:
                compare(task,answers,expected,0)
                played+=1
            for answers,expected in probes:
                compare(task,answers,expected,2)
                compare(task,answers+'unknown\n',expected,2)
                errors+=1
    print('relay:',len(tasks),'cases, minimum worst lookups',dict(sorted(counts.items())))
    print(played,'complete replays,',errors,'EOF and',errors,'invalid-reply checks')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('tool',type=Path)
    p.add_argument('memory',type=Path,nargs='?')
    args=p.parse_args()
    check(args.tool.resolve(),args.memory)
