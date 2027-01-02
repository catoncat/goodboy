"""Verify all public transcripts. Run from repo root: python3 -B judge.py build/goodboy [MEMORY] [--plans]."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import permutations
from pathlib import Path
import argparse
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
NAMES = (['test-'+str(i) for i in range(4)] + ['expose-'+str(i) for i in range(4)] +
         ['charge-tray', 'studio-exposure'])


def oracle(task):
    stock,target,limit,charge,studio,order = task
    target,limit = int(target),int(limit)
    costs = [1]*8+[int(charge),int(studio)]
    order = tuple(map(int,order))
    assert sorted(order)==list(range(10))
    starts = tuple(sorted(set(permutations(map(int,stock)))))
    # Keep a row per initial assignment even when two batteries later converge.
    def branches(rows,op):
        groups = defaultdict(list)
        for origin,powers in rows:
            levels = list(powers)
            reply = None
            if op == 8:
                levels = [min(v+1,3) for v in levels]
            elif op != 9:
                unit = op%4
                if op<4:
                    reply = ('dark','spent','ready','ready')[levels[unit]]
                elif not levels[unit]:
                    return {}
                levels[unit] = max(0,levels[unit]-1)
            groups[reply].append((origin,tuple(levels)))
        return {answer:tuple(states) for answer,states in groups.items()}

    def valid(rows,need,left,cap,op):
        after = need - int(op in (4,5,6,7,9))
        if cap<int(op<4) or left-costs[op]<after:
            return False
        children = branches(rows,op)
        if not children:
            return False
        return all(possible(g,after,left-costs[op],cap-int(op<4)) for g in children.values())

    @lru_cache(None)
    def possible(rows,need,left,cap):
        # Compare to the published action order only AFTER determining whether
        # a policy exists under an explicit cap on the number of questions.
        return not need or any(valid(rows,need,left,cap,op)
                               for op in (9,8,4,5,6,7,0,1,2,3))

    def minimum(rows,need,left):
        return next((cap for cap in range(left-need+1) if possible(rows,need,left,cap)),None)

    start = tuple(enumerate(starts))
    q = minimum(start,target,limit)
    traces,prefixes = {},{}
    def walk(rows,need,left,answers,log):
        if not need:
            for index,_ in rows:
                traces[index]=(answers,log+'done\n',limit-left)
            return
        cap = minimum(rows,need,left)
        op = next(op for op in order if valid(rows,need,left,cap,op))
        log += ('ask ' if op<4 else 'do ')+NAMES[op]+'\n'
        if op<4:
            prefixes[answers]=log
        for reply,g in branches(rows,op).items():
            consume = int(4<=op<8 or op==9)
            walk(g,need-consume,left-costs[op],answers if reply is None else answers+reply+'\n',log)
    if q is not None:
        walk(start,target,limit,'','')
        assert sorted(traces)==list(range(len(start)))
        assert max(a.count('\n') for a,s,t in traces.values())==q
        assert max(t for a,s,t in traces.values())<=limit
    possible.cache_clear()
    return q,traces,prefixes


def check(tool,memory,plans):
    cases=[s.split('\t') for s in (HERE/'cases.tsv').read_text().splitlines()]
    assert len(cases)==len(set(map(tuple,cases)))==24
    counts=Counter()
    played=errors=0
    plan_runs=plan_errors=refused=0
    with tempfile.TemporaryDirectory(prefix='gb-flashes-') as tmp:
        app=Path(tmp)/'controller'
        flags=['--memory',memory] if memory else []
        subprocess.run([tool,'controller',*flags,app,HERE/'model.boy'],check=True,timeout=60)
        def verify(command,answer,log,code):
            p=subprocess.run(command,input=answer,text=True,capture_output=True,timeout=60)
            if (p.stdout,p.returncode)!=(log,code):
                raise AssertionError((command,answer,log,code,p.stdout,p.returncode,p.stderr[-250:]))
        for i,row in enumerate(cases):
            q,traces,prefixes=oracle(row)
            if i%2:
                assert row[:-1]==cases[i-1][:-1] and row[-1]==cases[i-1][-1][::-1] and q==previous
            previous=q
            counts[str(q)]+=1
            def replay(command):
                for a,s,t in traces.values():
                    verify(command,a,s,0)
                for a,s in prefixes.items():
                    verify(command,a,s,2)
                    verify(command,a+'unknown\n',s,2)
            if q is None:
                verify([app,*row],'','',3)
            else:
                replay([app,*row])
                played+=len(traces)
                errors+=len(prefixes)

            # Compare the two orderings of a deep tree, the remaining
            # observation counts, and a refusal with no generated program.
            if plans and i+1 in (3,4,5,7,13,21):
                src=Path(tmp)/f'plan{i+1}.boy'
                exe=src.with_suffix('')
                cmd=[tool,'plan',*flags,src,HERE/'model.boy','--',*row]
                verify(cmd,'','',3 if q is None else 0)
                if q is None:
                    assert not src.exists()
                    refused+=1
                else:
                    subprocess.run([tool,'release',exe,src],check=True,timeout=60)
                    replay([exe])
                    plan_runs+=len(traces)
                    plan_errors+=len(prefixes)
    print('flash kits:',len(cases),'minimum worst observations',dict(sorted(counts.items())))
    print(played,'complete replays,',errors,'EOF and',errors,'invalid-answer checks')
    if plans:
        print('standalone plans:',plan_runs,'complete replays,',plan_errors,'EOF and',
              plan_errors,'invalid-answer checks,',refused,'refused without output')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tool',type=Path)
    parser.add_argument('memory',nargs='?',type=Path)
    parser.add_argument('--plans',action='store_true',help='spot check independent plan binaries')
    args=parser.parse_args()
    check(args.tool.resolve(),args.memory,args.plans)
