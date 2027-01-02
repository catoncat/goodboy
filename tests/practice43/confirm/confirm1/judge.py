"""Independent check of the bilingual title controller and emitted action programs.

Run from the project root: python3 -B tests/practice43/confirm/confirm1/judge.py
The optional positional arguments are the Goodboy driver and a memory file.
"""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MODEL = HERE/'model.boy'
SHIFTS = ((-1,0), (1,0), (0,-1), (0,1), (-1,-1), (1,1))
LABELS = ('tighten-upper expand-upper tighten-lower expand-lower tighten-both '
          'expand-both upper-overflow lower-overflow fit-upper fit-lower').split()


def done(rows):
    return all(x in (3,4) and y in (3,4) for x,y in rows)


def move(row, key):
    x,y = row
    if key < 6:
        dx,dy = SHIFTS[key]
        return None, (x+dx, y+dy)
    if key < 8:
        return row[key-6] > 4, row
    return None, ((3,y) if key == 8 else (x,3))


def oracle(task):
    """Test increasing inspection allowances. Keep every original edition,
    including duplicates after an adjustment, in its observation history."""
    limit = int(task[:2])
    cost = [1]*8 + list(map(int,task[2:4]))
    coded = task[4] == 'B'
    order = list(map(int,task[5:15]))
    start = tuple((int(a),int(b)) for a,b in zip(task[15::2],task[16::2]))
    assert sorted(order) == list(range(10)) and len(task) == 15+2*len(start)

    @lru_cache(None)
    def branches(rows, key):
        groups = defaultdict(list)
        for row in rows:
            reply,new = move(row,key)
            if min(new)<0 or max(new)>7:
                return {}
            groups[reply].append(new)
        return {reply:tuple(group) for reply,group in groups.items()}

    def works(rows, left, allowance, key):
        if cost[key]>left or (key in (6,7) and not allowance):
            return False
        groups = branches(rows,key)
        return bool(groups) and all(
            possible(group,left-cost[key],allowance-int(reply is not None))
            for reply,group in groups.items())

    @lru_cache(None)
    def possible(rows, left, allowance):
        return done(rows) or any(works(rows,left,allowance,key) for key in range(10))

    def minimum(rows, left):
        return next((q for q in range(left+1) if possible(rows,left,q)),None)

    optimum = minimum(start,limit)
    scripts = []
    probes = set()
    if optimum is not None:
        for current in start:
            left,rows = limit,start
            answers = stdout = ''
            asks = 0
            while not done(rows):
                # Re-optimize even if another branch sets the global worst case.
                q = minimum(rows,left)
                key = next(k for k in order if works(rows,left,q,k))
                label = 'key-'+str((7*key+3)%10) if coded else LABELS[key]
                reply,current = move(current,key)
                rows = branches(rows,key)[reply]
                left -= cost[key]
                assert left>=0 and current in rows
                if reply is None:
                    stdout += 'do '+label+'\n'
                else:
                    stdout += 'ask '+label+'\n'
                    probes.add((answers,stdout))
                    words = ('Z','A') if coded else ('clear','over')
                    answers += words[reply]+'\n'
                    asks += 1
            assert done((current,))
            scripts.append((answers,stdout+'done\n',asks,limit-left))
        assert max(s[2] for s in scripts)==optimum
    possible.cache_clear()
    branches.cache_clear()
    return optimum,scripts,sorted(probes)


def call(*args, stdin='', code=0, expected=None):
    p = subprocess.run(args,input=stdin,text=True,capture_output=True,timeout=30)
    if p.returncode!=code or (expected is not None and p.stdout!=expected):
        raise AssertionError((args,stdin,code,expected,p.returncode,p.stdout,p.stderr[-500:]))
    return p.stdout


def judge(g, memory, d):
    tasks = (HERE/'cases.tsv').read_text().splitlines()
    assert len(set(tasks))==len(tasks)==40
    controller,writer = d/'controller',d/'writer'
    call(g,'controller','--memory',memory,controller,MODEL)
    # Compile the same plan writer only once for this parameterized model.
    mem = call(g,'emit','--read-experience',memory).strip()
    assert len(mem)==30 and mem.isascii() and mem.isdigit()
    lib = g.with_name('action.boy')
    shape = call(g.with_name('goodboy-cc'),'--experience-shape',lib,MODEL)
    src = d/'writer.boy'
    src.write_text(shape+'fn main() -> int { return ap_guided(false,"'+mem+'"); }\n')
    call(g,'release',writer,lib,g.with_name('experience.boy'),src,MODEL)
    bodies,dispatch,tests = [],[],[]
    counts = Counter()
    for i,task in enumerate(tasks):
        q,scripts,probes = oracle(task)
        counts[str(q)] += 1
        if q is None:
            call(controller,task,code=3,expected='')
            call(writer,task,code=3,expected='')
            continue
        program = call(writer,task)
        assert f'Worst observations {q}, deadline {int(task[:2])}.' in program
        assert program.count('fn main()')==1
        bodies.append(program.replace('fn main()',f'fn title{i}()',1))
        dispatch.append(f'if n=={i} {{ return title{i}(); }}')
        tests.append((i,task,scripts,probes))

    # Only the public task index chooses a body. No true edition is supplied.
    bundle,app = d/'titles.boy',d/'titles'
    bundle.write_text('\n'.join(bodies+['fn main() -> int { let n=parse(arg(0u));']+
                                dispatch+['return 1; }']))
    call(g,'release',app,bundle)
    replays = prefixes = 0
    for i,task,scripts,probes in tests:
        for exe,arg in ((controller,task),(app,str(i))):
            for answers,expected,_,_ in scripts:
                call(exe,arg,stdin=answers,expected=expected)
            for answers,expected in probes:
                call(exe,arg,stdin=answers,code=2,expected=expected)
                call(exe,arg,stdin=answers+'unknown\n',code=2,expected=expected)
        replays += len(scripts)
        prefixes += len(probes)
    assert counts == {'0':15,'1':5,'2':8,'3':6,'None':6} and replays==152
    print('confirm1: 40 cases, minimum worst inspections',dict(sorted(counts.items())))
    print(f'controller and plan writer each refused {counts["None"]} infeasible cases')
    print(f'controller and generated programs each passed {replays} edition replays '
          '(deadlines, exact actions and ties), '
          f'{prefixes} EOF and {prefixes} unknown-answer checks')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('goodboy',type=Path,nargs='?',default=Path('build/goodboy'))
    p.add_argument('memory',type=Path,nargs='?',default=Path('evidence/practice43/revised/course.mem'))
    args = p.parse_args()
    with tempfile.TemporaryDirectory(prefix='gb-title-') as tmp:
        judge(args.goodboy.resolve(),args.memory.resolve(),Path(tmp))
