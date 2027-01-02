"""Portable work orders. No solver, target words, or model calls in the interface."""
from itertools import permutations, product
from random import Random

def emit(r, buttons, order, accept, impossible=False):
    n=len(buttons[0])
    goal=list(range(n))
    for a in order:
        goal=[buttons[a][i] for i in goal]
    if impossible:
        # A cancellation has to put the first monitor back at 'waiting'.
        goal[1]=0
    r.shuffle(buttons)
    wiring=r.sample(range(n),n)
    line=[n,len(buttons)]
    for col in buttons+[goal]:
        coded=[n]*n
        for x in range(n):
            if col is not goal or accept[x]:
                coded[wiring[x]]=wiring[col[x]]
        line.extend(coded)
    print(*line)

def sql(k):
    # Kleene 3-valued predicates: False=0, NULL=1, True=2.
    r=Random(70031+k)
    rows=list(product(range(3),repeat=3))
    ids={row:i for i,row in enumerate(rows)}
    def apply(row, spec):
        dest,src,op=spec
        a,b=row[dest],row[src]
        v=(min(a,b),max(a,b),2-a,b if a==1 else a)[op]
        return ids[row[:dest]+(v,)+row[dest+1:]]
    srcs=r.sample(list(permutations(range(3),2)),5)
    ops=[0,1,2,3,r.randrange(4)]
    defs=[(*pair,op) for pair,op in zip(srcs,ops)]
    buttons=[[apply(row,d) for row in rows] for d in defs]
    # One pass through the fixed cleaning commands, then a partial second pass.
    order=r.sample(range(5),5)+r.sample(range(5),2+k%3)
    emit(r,buttons,order,[k%3!=1 or row[k%3]!=1 for row in rows])

def audit(k):
    # One broadcast goes to unrelated in-flight compliance monitors.
    r=Random(86119+k)
    cancel=k>=12
    sizes=[3,3,4,4] if cancel else [3,4,4,4,5,5,6]
    alphabet=range(4)
    buttons=[[] for _ in alphabet]
    for size in sizes:
        template=r.choices(alphabet,k=size)
        for event,button in enumerate(buttons):
            offset=len(button)
            button.extend(offset+i+int(expected==event)
                          for i,expected in enumerate(template))
            button.append(offset+size)
    order=r.sample(alphabet,4)+r.sample(alphabet,3+k%2)
    emit(r,buttons,order,[True]*len(buttons[0]),cancel)

if __name__=='__main__':
    for i in range(12): sql(i)
    for i in range(14): audit(i)
