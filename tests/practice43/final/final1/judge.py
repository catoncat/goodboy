"""Independent library staffing oracle. Run from the Goodboy repository root.

    python3 -B path/to/judge.py [build/goodboy [memory]] [--plans]
"""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def oracle(args):
    n, total, deadline, early, late, delay, reverse = map(int,args)
    names = range(2*n)
    teams = (range(n),range(n,2*n))
    worlds = [set(w) for w in combinations(names,total) if min(w)<n<=max(w)]
    start = (1 << len(worlds))-1
    people = {i:sum(1 << j for j,w in enumerate(worlds) if i in w) for i in names}
    rates = (early,late)
    actions = []
    # Each question stores the possible roster indices under every answer.
    for i in names:
        actions.append(('ask check-'+str(i),1,{0:start^people[i],1:people[i]},None,None))
    if delay:
        for i in range(n):
            groups = defaultdict(int)
            for j,w in enumerate(worlds):
                groups[len(w & {i,n+i})] |= 1 << j
            actions.append(('ask tally-'+str(i),delay,groups,None,None))
    for i in names:
        actions.append(('do assign-'+str(i),1,None,i//n,people[i]))
    actions.append(('do relief-open',early,None,0,start))
    actions.append(('do relief-close',late,None,1,start))
    if reverse:
        actions.reverse()
    questions = [a for a in actions if a[2] is not None]

    # A booking never changes an answer and never makes the other shift harder.
    # Hence the fastest schedule under an inspection cap can defer all bookings.
    # Its leaves cost one per guaranteed volunteer, otherwise the relief fee.
    @lru_cache(None)
    def fastest(mask, todo, checks):
        best = sum(1 if any(mask & people[i] == mask for i in teams[t]) else rates[t]
                   for t in todo)
        if checks and best > len(todo)+1:
            for _,cost,groups,_,_ in questions:
                if cost+len(todo) >= best:
                    continue
                parts = [v & mask for v in groups.values() if v & mask]
                if len(parts) > 1:
                    worst = max(fastest(v,todo,checks-1) for v in parts)
                    best = min(best,cost+worst)
        return best

    def minimum(mask,todo,left):
        return next((q for q in range(left+1) if fastest(mask,todo,q)<=left),None)

    def first(mask,todo,left):
        # Reintroduce the published tie order, including early bookings.
        q = minimum(mask,todo,left)
        assert q is not None
        for line,cost,groups,t,usable in actions:
            if cost>left:
                continue
            if groups is not None:
                if q and all(fastest(v&mask,todo,q-1)<=left-cost
                             for v in groups.values() if v&mask):
                    return line,cost,groups,todo
            elif t in todo and mask&usable == mask:
                rest = tuple(s for s in todo if s!=t)
                if fastest(mask,rest,q)<=left-cost:
                    return line,cost,None,rest
        raise AssertionError('missed a certified action')

    opt = minimum(start,(0,1),deadline)
    replays,prefixes = [],set()
    if opt is not None:
        for j in range(len(worlds)):
            mask,todo,left = start,(0,1),deadline
            answers = log = ''
            checks = 0
            while todo:
                label,cost,groups,todo = first(mask,todo,left)
                left -= cost
                log += label+'\n'
                if groups is not None:
                    prefixes.add((answers,log))
                    reply = next(k for k,v in groups.items() if v&(1<<j))
                    mask &= groups[reply]
                    answers += str(reply)+'\n'
                    checks += 1
                assert mask&(1<<j) and left>=0
            replays.append((answers,log+'done\n',checks))
        assert max(r[2] for r in replays)==opt
    fastest.cache_clear()
    return opt,replays,sorted(prefixes)


def check(tool,memory,plans):
    cases = [line.split('\t') for line in (HERE/'cases.tsv').read_text().splitlines()]
    assert len(cases)==30 and len(set(map(tuple,cases)))==len(cases)
    counts = Counter()
    played = errors = 0
    offline = failures = 0
    with tempfile.TemporaryDirectory(prefix='gb-rosters-') as tmp:
        app = Path(tmp)/'staff'
        flags = ['--memory',memory] if memory else []
        subprocess.run([tool,'controller',*flags,app,HERE/'model.boy'],check=True,timeout=60)
        def verify(command,stdin,stdout,code):
            p = subprocess.run(command,input=stdin,capture_output=True,text=True,timeout=15)
            if (p.returncode,p.stdout)!=(code,stdout):
                raise AssertionError((command,stdin,code,stdout,p.returncode,p.stdout,p.stderr[-256:]))
        for i,row in enumerate(cases):
            q,scripts,prefixes = oracle(row)
            counts[str(q)] += 1
            if i%2:
                assert cases[i-1][:-1]==row[:-1] and q==prior
            prior = q
            cmd = [app,*row]
            if q is None:
                verify(cmd,'','',3)
            else:
                for replies,expected,_ in scripts:
                    verify(cmd,replies,expected,0)
                    played += 1
                for replies,expected in prefixes:
                    verify(cmd,replies,expected,2)
                    verify(cmd,replies+'unexpected\n',expected,2)
                    errors += 1
            # One refusal, both orderings of a 48-roster case, and a silent case.
            if plans and i+1 in (1,21,22,30):
                src = Path(tmp)/f'row{i+1}.boy'
                exe = src.with_suffix('')
                plan = [tool,'plan',*flags,src,HERE/'model.boy','--',*row]
                verify(plan,'','',3 if q is None else 0)
                if q is None:
                    assert not src.exists()
                    failures += 1
                    continue
                subprocess.run([tool,'release',exe,src],check=True,timeout=60)
                for replies,expected,_ in scripts:
                    verify([exe],replies,expected,0)
                    offline += 1
    print('staffing:',len(cases),'cases, minimum worst questions',dict(sorted(counts.items())))
    print(played,'complete replays,',errors,'EOF and',errors,'unknown-answer checks')
    if plans:
        print('standalone plans:',offline,'complete replays,',failures,'refused without output')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('tool',type=Path,nargs='?',default=Path('build/goodboy'))
    p.add_argument('memory',type=Path,nargs='?')
    p.add_argument('--plans',action='store_true',help='also compile and replay selected plans')
    args = p.parse_args()
    check(args.tool.resolve(),args.memory,args.plans)
