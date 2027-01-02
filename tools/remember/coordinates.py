"""Integer changes of coordinates for ordered-pair histories.

Both directions are retained. A hidden word is an integer combination of
future responses, and every future response is recovered by an integer
readout. There is no runtime division or reliance on no-overflow histories.
"""
from pathlib import Path
import random,time,sys,math,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'tools/intent42'))
from future import Contract,compile_program
from discover import literal,MASK,sha

def transpose(rows):
    return [list(x) for x in zip(*rows)]

def score(plan):
    arrays=[v for rows in (plan['add'],plan['read']) for row in rows for v in row]
    return [len(plan['project']),sum(bool(x) for x in arrays),sum(abs(x).bit_length() for x in arrays)]

def proof(m,p):
    add=p['add']; read=p['read']; project=p['project']
    d=len(m);k=len(project)
    assert len(add)==len(read)==d and all(len(a)==k for a in add+read)
    # Verify both maps directly rather than trusting the elimination steps.
    for i,row in enumerate(m):
        for j,a in enumerate(project):
            if sum(c*v for c,v in zip(a,row,strict=True))!=add[i][j]:
                raise ValueError(('hidden coordinate',i,j))
        for j,out in enumerate(read):
            if sum(c*v for c,v in zip(out,add[i],strict=True))!=row[j]:
                raise ValueError(('readout',i,j))

def factor(m,order):
    d=len(m)
    cols=transpose(m)
    q=[[int(i==j) for j in range(d)] for i in range(d)]
    inverse=transpose(q)
    changes=0
    def swap(a,b):
        nonlocal changes
        for table in (cols,q,inverse): table[a],table[b]=table[b],table[a]
        changes+=1
    def alter(a,b,k):
        nonlocal changes
        if not k:return
        for table in (cols,q): table[a]=[x+k*y for x,y in zip(table[a],table[b])]
        inverse[b]=[x-k*y for x,y in zip(inverse[b],inverse[a])]
        if any(abs(x).bit_length()>2048 for row in (q[a],inverse[b]) for x in row):
            raise OverflowError('temporary integer budget')
        changes+=1
    n=0
    for i in order:
        if n==d: break
        # Reduce every surviving coordinate in this input direction together.
        while True:
            pool=[j for j in range(n,d) if cols[j][i]]
            if not pool: break
            pos=min(pool,key=lambda j:abs(cols[j][i]))
            if pos!=n: swap(n,pos)
            pivot=cols[n][i]
            if len(pool)==1:
                if pivot<0:
                    for table in (cols,q,inverse): table[n]=[-v for v in table[n]]
                for j in range(n):
                    den=abs(pivot)
                    alter(j,n,-((cols[j][i]+den//2)//den))
                n+=1
                break
            for j in range(n+1,d):
                if cols[j][i]:
                    alter(j,n,-(cols[j][i]//pivot))
    assert all(not any(row) for row in cols[n:])
    plan=dict(add=[list(r) for r in zip(*cols[:n])] if n else [[] for _ in m],
              read=transpose(inverse[:n]) if n else [[] for _ in m],
              project=q[:n],changes=changes)
    plan['score']=score(plan)
    return plan

def synthesize(m,trials=5):
    start=time.process_time()
    n=len(m)
    natural=list(range(n))
    rng=random.Random(int(sha(str(m).encode())[:16],16))
    orders=[natural,sorted(natural,key=lambda i:(math.gcd(*m[i]),sum(map(abs,m[i]))),reverse=True)]
    orders.extend(rng.sample(natural,n) for _ in range(max(0,trials-2)))
    contenders=[];costs=[]
    for order in orders[:trials]:
        try:
            plan=factor(m,order)
        except OverflowError:
            costs.append(None);continue
        contenders.append(plan)
        costs.append(plan['score'])
    if not contenders:
        identity=[[int(i==j) for j in range(n)] for i in range(n)]
        direct=dict(add=m,read=identity,project=identity,changes=0)
        direct['score']=score(direct);contenders=[direct]
    best=min(contenders,key=lambda p:p['score'])
    proof(m,best)
    best.update(costs=costs,work_s=time.process_time()-start)
    return best

def affine(column):
    diff=(column[1]-column[0]) if len(column)>1 else 0
    if any(x!=column[0]+diff*i for i,x in enumerate(column)): return
    parts=[]
    if diff: parts.append('x' if diff==1 else f'{literal(diff)} * x')
    if column[0] or not diff: parts.append(literal(column[0]))
    return '('+' + '.join(parts)+')'

def emit(c,p,inline=True):
    # Lower small derived states into independent scalars, and try to replace
    # entire finite projections with affine formulas. Test every domain value.
    k=len(p['project']);d=c.d
    if not inline or k>16:
        plan=dict(kept=list(range(k)),read=p['read'],add=p['add'],stack_classes=d)
        return compile_program(c,plan)
    initial=[];push=[];pop=[];scope=[];tables={}
    def exp(row):
        a=affine(row)
        if a: return a
        key=tuple(row)
        if key not in tables:
            name='coef'+str(len(tables))
            initial.append(f'let {name} = new u32[{d}u];')
            for i,x in enumerate(row):
                if x: initial.append(f'{name}[{i}u] = {literal(x)};')
            tables[key]=name
        return tables[key]+'[x]'
    for j,(a,b) in enumerate(zip(transpose(p['add']),transpose(p['read']))):
        v='m'+str(j)
        scope.append(f'var {v} = 0u;')
        update=exp(a);weight=exp(b)
        push.extend([f'paid = paid + {v} * {weight};',f'{v} = {v} + {update};'])
        pop.extend([f'{v} = {v} - {update};',f'paid = paid - {v} * {weight};'])
    if c.undo or c.length:
        scope.append('var depth = 0u;')
        push.insert(0,'depth = depth + 1u;')
    undo=''
    if c.undo:
        scope.append('let stack = new u32[len(line)];')
        push.insert(0,'stack[depth] = x;')
        undo=''' else if code == 45u {
                if depth > 0u {
                    depth = depth - 1u;
                    let x = stack[depth];
                    '''+'\n                    '.join(pop)+'''
                }
            }'''
    show='print(show(paid));' if not c.length else 'print(show(paid) + " " + show(depth));'
    return '''fn main() {
    '''+'\n    '.join(initial)+'''
    while true {
        let line = read_line();
        if eof() { break; }
        var paid = 0u;
        '''+'\n        '.join(scope)+'''
        each i in len(line) {
            let code = line[i];
            if code == 33u { '''+show+' }'+undo+''' else {
                let x = code - 48u;
                if x >= '''+str(d)+'''u { panic("bad event"); }
                '''+'\n                '.join(push)+'''
            }
        }
        '''+show+'''
    }
}
'''
