"""Compile the part of a finite stream that can still affect a future observation."""
from fractions import Fraction
from pathlib import Path
from collections import defaultdict
import hashlib,itertools,json,random,sys,time
from front import parse,require
from compiler import ROOT,HERE
from discover import MASK,literal,sha

class Contract:
    def __init__(self,text):
        lines=[s.split('#',1)[0].strip() for s in text.splitlines()]
        lines=[s for s in lines if s]
        require(len(lines)>=4 and lines[1].startswith('allow ') and lines[2].startswith('observe '),
                'declare allowed operations and observations after the stream')
        ops=[s.strip() for s in lines[1][6:].split(',')]
        out=[s.strip() for s in lines[2][8:].split(',')]
        require(sorted(ops) in (['append'],['append','undo']),'expected append and optional undo')
        require(sorted(out) in (['total'],['length','total']),'expected total and optional length')
        self.undo='undo' in ops
        self.length='length' in out
        self.source=text
        self.spec=parse('\n'.join(lines[:1]+lines[3:]))
        require(self.spec.mode=='total' and len(self.spec.binders)==2,'expected an ordered-pair total')
        self.d=self.spec.size
        self.m=[tuple(row[:self.d]) for row in self.spec.matrix()[:self.d]]

    def records(self,history):
        return [self.spec.decode(x) if isinstance(x,int) else x for x in history]

    def encode(self,history):
        require(isinstance(history,list),'expected an array of records')
        result=[]
        for item in history:
            if item=='undo' and self.undo: result.append(item)
            elif item=='?': result.append(item)
            else: result.append(self.spec.encode(item))
        return result

    def summary(self,h):
        total=0
        z=[0]*self.d
        for x in h:
            total=(total+z[x])&MASK
            z=[(a+b)&MASK for a,b in zip(z,self.m[x])]
        return ((total,len(h)&MASK) if self.length else (total,)),tuple(z)

    def spark(self,h,g):
        # Every shortest distinguishing suffix contains no adjacent push/pop.
        # It therefore consists of pops followed by pushes. Once the two
        # response vectors agree, no run of pushes can separate the states.
        require(all(isinstance(x,int) and 0<=x<self.d for x in [*h,*g]),'expected two append histories')
        candidate=None
        for k in range(1+(max(len(h),len(g)) if self.undo else 0)):
            a,b=self.summary(h),self.summary(g)
            if a[0]!=b[0]:
                candidate=(['undo']*k,a[0],b[0]);break
            if candidate: break
            x=next((j for j in range(self.d) if a[1][j]!=b[1][j]),None)
            if x!=None:
                candidate=(['undo']*k+[x],self.summary(h+[x])[0],self.summary(g+[x])[0])
            h,g=h[:-1],g[:-1]
        if candidate:
            ops,a,b=candidate
            return dict(equivalent=False,shortest=self.records(ops),steps=len(ops),left=a,right=b)
        return dict(equivalent=True,proof='same observations and all one-append responses at every reachable pop depth')

def migration(old,new,depth=3,cap=30000):
    require(old.spec.fields==new.spec.fields,'different record types')
    require(not old.undo,'quotient collision search expects an append-only old contract')
    seen={};n=0
    for length in range(depth+1):
        for h in itertools.product(range(old.d),repeat=length):
            if n>=cap: return dict(status='unknown',tested=n)
            n+=1
            h=list(h)
            key=old.summary(h)
            if key in seen:
                g=seen[key]
                result=new.spark(g,h)
                if not result['equivalent']:
                    return dict(status='old state insufficient',tested=n,historyA=old.records(g),
                                historyB=old.records(h),old=old.spark(g,h),new=result)
            else: seen[key]=h
    return dict(status='unknown',tested=n,depth=depth)

def basis(m,order):
    # Each column is the charge of one possible future record for every
    # possible past record. Retain actual questions rather than opaque latent
    # variables. Never divide a cumulative value at runtime.
    n=len(m)
    kept=[];pivot=[];coeff=[None]*n
    for j in order:
        r=[Fraction(row[j]) for row in m]
        weights=defaultdict(Fraction)
        for index,v,rewrite in pivot:
            factor=r[index]
            if not factor: continue
            r=[a-factor*b for a,b in zip(r,v)]
            for k,value in rewrite.items(): weights[k]+=factor*value
        if not any(r) and all(x.denominator==1 for x in weights.values()):
            coeff[j]={k:int(v) for k,v in weights.items() if v}
            continue
        k=len(kept);kept.append(j);coeff[j]={k:1}
        if any(r):
            key=next(i for i,x in enumerate(r) if x)
            norm=r[key]
            direction=[x/norm for x in r]
            rewrite={i:-v/norm for i,v in weights.items() if v}
            rewrite[k]=1/norm
            pivot.append((key,direction,rewrite))
    weights=[[row.get(i,0) for i in range(len(kept))] for row in coeff]
    # Proof over the integers implies the same identity for arbitrary-length
    # histories after unsigned 32-bit reduction, without a sampling premise.
    if not all(m[i][j]==sum(m[i][b]*a for a,b in zip(weights[j],kept))
               for i in range(n) for j in range(n)):
        raise ArithmeticError('invalid future basis')
    return dict(kept=kept,read=weights,add=[[row[k] for k in kept] for row in m],
                cost=[len(kept),sum(v!=0 for row in weights for v in row),
                      sum(abs(v) for row in weights for v in row)])

def refine(contract):
    # Initially retain only what is visible right now. Find two histories
    # indistinguishable by the proposed questions but separated by a legal
    # one-step continuation. The bounded examples order the questions only.
    # The independent full-matrix identity closes the unbounded proof.
    samples=[]
    for k in range(3):
        for h in itertools.product(range(contract.d),repeat=k):
            now,answers=contract.summary(h)
            samples.append((h,now,answers))
    kept=[];trace=[]
    while len(kept)<contract.d:
        seen={}
        for h,now,z in samples:
            key=now,tuple(z[j] for j in kept)
            if key in seen and seen[key][1]!=z:
                other,u=seen[key]
                j=max(range(contract.d),key=lambda x:abs(z[x]-u[x]))
                trace.append(dict(left=other,right=h,append=j,previous=now,
                                  results=[(now[0]+a[j])&MASK for a in (u,z)]))
                kept.append(j)
                break
            seen[key]=(h,z)
        else: break
    return kept+[j for j in range(contract.d) if j not in kept],trace

def synth(contract):
    start=time.process_time()
    m=contract.m;n=contract.d
    rng=random.Random(int(sha(str(m).encode())[:16],16))
    natural=list(range(n))
    refined,trace=refine(contract)
    orders=[natural,refined,natural[::-1],sorted(natural,key=lambda j:sum(row[j] for row in m))]
    for _ in range(5 if n<32 else 2): orders.append(rng.sample(natural,n))
    variants=[basis(m,o) for o in orders]
    plan=min(variants,key=lambda p:p['cost']).copy()
    # Two event labels are interchangeable on an undo stack only if both
    # their effect on every future question and their own charge agree.
    groups={};equiv=[]
    for j in natural:
        key=(m[j],tuple(row[j] for row in m))
        equiv.append(groups.setdefault(key,j))
    plan.update(refinements=trace,trials=[p['cost'] for p in variants],cpu_s=time.process_time()-start,
                equivalent_label=equiv,stack_classes=len(groups),dimension=n,
                undo=contract.undo,length=contract.length,source=contract.source)
    return plan

def compile_program(contract,plan,reference=False):
    d=contract.d
    w=d if reference else len(plan['kept'])
    init=[]
    if reference:
        init=[contract.spec.goodboy()]
        setup=[f'let coef = new u32[{d*d}u];',
               f'each i in {d}u {{ each j in {d}u {{ coef[i * {d}u + j] = charge(j,i); }} }}']
    else:
        setup=[]
        for name,rows in [('coef',plan['read']),('delta',plan['add'])]:
            if not w: continue
            setup.append(f'let {name} = new u32[{d*w}u];')
            for i,row in enumerate(rows):
                for j,x in enumerate(row):
                    if x: setup.append(f'{name}[{i*w+j}u] = {literal(x)};')
    def move(pop):
        op='-' if pop else '+'
        before=[];after=[]
        if reference:
            act=f'state[x] = state[x] {op} 1u;'
            (before if pop else after).append(act)
        if w:
            offset=f'x * {w}u + t'
            act=f'state[t] = state[t] {op} delta[{offset}];'
            body=[f'paid = paid {op} state[t] * coef[{offset}];']
            if not reference: body.insert(0 if pop else 1,act)
            before.append(f'each t in {w}u {{ '+' '.join(body)+' }')
        return ' '.join(before+after)
    state=[f'let state = new u32[{w}u];'] if w else []
    if contract.length or contract.undo: state.append('var depth = 0u;')
    if contract.undo:
        state.append('let stack = new u32[len(line)];')
        if plan['stack_classes']!=d and not reference:
            setup.append(f'let rep = new u32[{d}u];')
            setup.extend(f'rep[{i}u] = {x}u;' for i,x in enumerate(plan['equivalent_label']))
            push='stack[depth] = rep[x];'
        else: push='stack[depth] = x;'
        unroll=''' else if code == 45u {
                if depth > 0u {
                    depth = depth - 1u;
                    let x = stack[depth];
                    '''+move(True)+'''
                }
            }'''
    else: push='';unroll=''
    count='depth = depth + 1u;' if contract.length or contract.undo else ''
    ask='print(show(paid) + " " + show(depth));' if contract.length else 'print(show(paid));'
    return ''.join(init)+"""
fn main() {
    """+'\n    '.join(setup)+"""
    while true {
        let line = read_line();
        if eof() { break; }
        var paid = 0u;
        """+'\n        '.join(state)+"""
        each i in len(line) {
            let code = line[i];
            if code == 33u { """+ask+' }'+unroll+""" else {
                let x = code - 48u;
                if x >= """+str(d)+"""u { panic("bad event"); }
                """+push+' '+count+' '+move(False)+"""
            }
        }
        """+ask+"""
    }
}
"""
