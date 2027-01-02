"""Independent deadline oracle and black-box enactment. Standard library only."""
import argparse
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import select
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
BOXES = frozenset(range(5))
HISTORIES = tuple(frozenset(pair) for pair in combinations(BOXES, 2))
PANELS = (
    [(i,) for i in range(5)],
    [(0,1), (1,2), (2,3), (3,4), (4,0)],
    [(0,1), (0,2), (0,3), (0,4), tuple(BOXES)],
    [tuple(BOXES)]*5,
)
# Explicit external pin maps in physical units (X exchange, P patch, S scan).
PORTS = (
    'X0 X1 X2 X3 X4 P0 P1 P2 P3 P4 S0 S1 S2 S3 S4',
    'S1 X3 S0 X2 P4 X1 P3 X0 P2 S4 P1 S3 P0 S2 X4',
    'S4 S3 S2 S1 S0 P4 P3 P2 P1 P0 X4 X3 X2 X1 X0',
)
SIGNALS = (('tick-0','tick-1','tick-2'), ('ink-1','ink-2','ink-0'), ('amber-2','amber-1','amber-0'))

def marks(panel, port, damage):
    return sum(i in damage for i in PANELS[panel][port])

@lru_cache(None)
def deadline(panel, worlds, budget):
    # Immutable scanner: every repair in a successful history can be deferred
    # until after all reads. A box damaged in all remaining worlds can be
    # patched. A possibly damaged box needs the more expensive exchange.
    possible = frozenset.union(*worlds)
    certain = frozenset.intersection(*worlds)
    best = len(certain) + 3 * len(possible - certain)
    if budget:
        for j in range(5):
            groups = [tuple(w for w in worlds if marks(panel,j,w)==m) for m in range(3)]
            nonempty = [g for g in groups if g]
            if len(nonempty)>1:
                best = min(best, 1 + max(deadline(panel,g,budget-1) for g in nonempty))
    return best

def optimum(panel, ticks):
    return next((q for q in range(6) if deadline(panel,HISTORIES,q) <= ticks), -1)

def controls(layout):
    labels = [[f'port-{i}' for i in range(15)], [f'comet-{n}' for n in range(101,144,3)],
              [f'opal-{n}' for n in range(20,5,-1)]]
    return dict(zip(labels[layout],PORTS[layout].split()))

# The short table pairs each scenario with a wiring and naming change.
TRIALS = ((0, 5), (0, 6), (0, 10), (0, 12), (0, 14), (0, 15),
          (1, 14), (2, 5), (2, 14), (3, 14))

def sequence():
    for index,(panel,ticks) in enumerate(TRIALS):
        for layout in (0,1+index%2):
            yield f'b{panel}_{ticks:02}_{layout}', optimum(panel,ticks), ticks, panel, layout

def make_table():
    return ''.join('\t'.join(map(str,row))+'\n' for row in sequence())

def play(cmd, ticks, panel, layout, damage, decisions):
    buttons = controls(layout)
    serviced, answers = set(), []
    reads = elapsed = 0
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          bufsize=0) as p:
        try:
            for _ in range(ticks+1):
                if not select.select([p.stdout], [], [], 4)[0]:
                    raise TimeoutError('no next action')
                raw = p.stdout.readline()
                if not raw.endswith(b'\n'):
                    raise AssertionError(('missing line',raw))
                line = raw.decode('ascii').rstrip('\n')
                # Replaying the same public history must give the same step.
                prefix = tuple(answers)
                if decisions.setdefault(prefix,line) != line:
                    raise AssertionError(('private branching',prefix,line))
                if line == 'done':
                    assert damage <= serviced and elapsed <= ticks, (damage,serviced,elapsed)
                    p.stdin.close()
                    assert p.wait(timeout=4) == 0 and not p.stdout.read()
                    return reads,elapsed
                kind, name = line.split(' ')
                code = buttons[name]
                op, pos = code[0], int(code[1])
                elapsed += 3 if op=='X' else 1
                assert elapsed <= ticks, (damage,answers,line)
                answers.append(line)
                if op == 'S':
                    assert kind == 'ask'
                    reads += 1
                    answer = SIGNALS[layout][marks(panel,pos,damage)]
                    answers.append(answer)
                    p.stdin.write((answer+'\n').encode())
                else:
                    assert kind == 'do' and pos not in serviced
                    assert op == 'X' or (op == 'P' and pos in damage)
                    serviced.add(pos)
            raise AssertionError('no terminal event')
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()

def validate(cmd, expected, ticks, panel, layout):
    decisions = {}
    outcomes = [play(cmd,ticks,panel,layout,w,decisions) for w in HISTORIES]
    assert max(v for v,t in outcomes)==expected, outcomes
    return max(t for v,t in outcomes)

def check(tool, plans):
    with tempfile.TemporaryDirectory(dir=HERE) as temp:
        where = Path(temp)
        if not plans:
            subprocess.run([tool, 'controller', where/'live', HERE/'model.boy'], check=True, timeout=20)
        replayed = failed = 0
        for key,expected,ticks,panel,layout in sequence():
            inputs = list(map(str,(ticks,panel,layout)))
            if plans:
                source = where/(key+'.boy')
                r = subprocess.run([tool,'plan',source,HERE/'model.boy','--',*inputs],
                                   capture_output=True,timeout=20)
                assert r.returncode==(3 if expected<0 else 0), (key,r.returncode,r.stderr)
                assert source.exists()==(expected>=0)
                if expected>=0:
                    exe = where/key
                    subprocess.run([tool,'release',exe,source],check=True,timeout=20)
                    cmd = [exe]
            else:
                cmd = [where/'live',*inputs]
                if expected<0:
                    r = subprocess.run(cmd,input=b'',capture_output=True,timeout=8)
                    assert r.returncode==3 and not r.stdout, (key,r.returncode,r.stderr)
            if expected<0:
                print(key,'infeasible',flush=True)
                failed += 1
            else:
                worst = validate(cmd,expected,ticks,panel,layout)
                print(key,'reads',expected,'max ticks',worst,flush=True)
                replayed += len(HISTORIES)
        print('replays',replayed,'no guarantee',failed)

def main():
    if not __debug__:
        raise RuntimeError('run without Python -O')
    parser=argparse.ArgumentParser()
    parser.add_argument('tool',nargs='?',default='build/goodboy')
    parser.add_argument('--plans',action='store_true')
    parser.add_argument('--oracle',action='store_true')
    opts=parser.parse_args()
    assert make_table()==(HERE/'cases.tsv').read_text()
    for panel in range(4):
        print('panel',panel, [deadline(panel,HISTORIES,q) for q in range(6)])
    if not opts.oracle:
        check(opts.tool,opts.plans)

if __name__ == '__main__':
    main()
