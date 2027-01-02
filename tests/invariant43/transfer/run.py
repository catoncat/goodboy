"""Recheck public development maps. Usage: python3 -B run.py ROOT MODEL OUT"""
import csv
import hashlib
import sys
import subprocess
from pathlib import Path

if len(sys.argv) != 4 or not __debug__:
    raise SystemExit(__doc__ + ' (requires Python assertions)')
root, model, out = (Path(x).resolve() for x in sys.argv[1:])
sys.path[:0] = [str(root/'tests'/s) for s in ('transfer43','experience43')]
import transfer as maps
import cavecheck
import judge

def sha(data):
    return hashlib.sha256(data).hexdigest()

def lines(records):
    return ('\n'.join(records)+'\n').encode()

def write(name, header, rows):
    with (out/name).open('w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(rows)

def invoke(args, data):
    result = subprocess.check_output([model, *map(str,args)],input=data,timeout=60)
    ans = result.decode().splitlines()
    assert len(ans)==len(cases)
    return ans

def certify(old, other):
    """Check labelled outputs for every reachable pair, starting even at wildcards."""
    n, u, goal = judge._world(old)
    m, v, other_goal = judge._world(other)
    assert n<=m and len(u)==len(v)
    assert other_goal==[m if a==n else a for a in goal]+[m]*(m-n)
    observable=set(goal)-{n}
    todo=[(i,i) for i in range(n)]
    seen=set(todo)
    while todo:
        i,j=todo.pop()
        assert i==j or (i not in observable and j not in observable)
        for left,right in zip(u,v):
            pair=(left[i],right[j])
            if pair not in seen:
                seen.add(pair)
                todo.append(pair)
    changed=sum(x!=y for a,b in zip(u,v) for x,y in zip(a,b))
    return n,m,len(seen),changed

def oracle(k,grid,cave):
    count,lucky=official[k]
    cavecheck.check(grid,cave,count,lucky,'?')
    if not lucky:
        return '-'
    depth=lengths.get(k,judge.MAX_DEPTH)
    text=cavecheck._first(tuple(grid),cave,depth) or '_'
    if k in lengths:
        assert len(text)==depth and depth>judge.MAX_DEPTH
    else:
        cavecheck.check(grid,cave,count,lucky,text)
    return text

out.mkdir(exist_ok=True,parents=True)
memory=(root/'evidence/invariant43/memory.txt').read_bytes()
assert sha(memory)=='e92e150eeeffe18943da2deee873cc6e40ec059e1248578913f0b2b0fba07f42'
policies={str(x):[x] for x in (0,124,167,338,456)}
for row in memory.decode().splitlines():
    if row.startswith('gate '):
        _,idx,*rest=row.split()
        policies['g'+idx]=[int(x) for x in rest[:4]]
assert list(policies)[-5:]==['g'+str(i) for i in range(5)]
# Development-only ablations chosen after reading the primary results. For
# each quotient policy, run the identical row order without quotienting.
controls={'338':'49','456':'167','449':'160'}
for x in ('49','160','449'):
    policies[x]=[int(x)]
cases={k:(g,c) for k,g,c,n in maps.boards() if 2<=n<=64}
assert len(cases)==125
old=[maps.encode(maps.convert(*gc)) for gc in cases.values()]
changed=invoke(('edit',64),lines(old))
inputs={'orig':old,'edit64':changed}
proofs=[certify(a,b) for a,b in zip(old,changed)]
print('caves',len(cases),'changed',sum(a!=b for a,b in zip(old,changed)),
      'all-word product states',sum(p[2] for p in proofs),flush=True)
print('sha256 model',sha(model.read_bytes()),'memory',sha(memory))
print('sha256 inputs',*[sha(lines(v)) for v in inputs.values()])
results={}
for budget in maps.BUDGETS:
    for view, records in inputs.items():
        for name, args in policies.items():
            group={}
            for key, output in zip(cases,invoke([*args,budget],lines(records))):
                cols=output.split()
                code=int(cols.pop(0)) if len(args)==4 else args[0]
                word,reads,tries,calls,trace=cols
                assert 0<=int(reads)<=budget and code in args[-2:]
                group[key]=(code,word,int(reads),int(tries),int(calls),trace)
            results[budget,view,name]=group

# No reference answer enters inference or search. The old evidence only sets
# the independent grid BFS limit on four positives beyond the learner's bound.
official=maps.official()
with (root/'evidence/transfer43/unresolved.csv').open() as f:
    lengths={r['case']:int(r['length_if_lucky']) for r in csv.DictReader(f) if r['lucky']=='1'}
assert len(lengths)==4
ref={key:oracle(key,*gc) for key,gc in cases.items()}
proofrows=[]
strict={}
for i,key in enumerate(cases):
    count,lucky=official[key]
    x,y=old[i],changed[i]
    assert sum(v!=proofs[i][0] for v in judge._world(x)[2])==count
    for view,data in inputs.items():
        strict[view,key]=judge.reference(data[i])
        assert strict[view,key] in ('?',ref[key])
    proofrows.append([key,*proofs[i],count,int(lucky),ref[key],strict['orig',key],strict['edit64',key]])
write('proofs.csv','case cells edit_cells pairs changed_old_cells starts lucky exact generic_orig generic_edit',proofrows)
raw=[]
solved={}
for (budget,view,name),group in results.items():
    good=set()
    for i,(key,(code,word,cost,trials,calls,trace)) in enumerate(group.items()):
        if word=='?':
            verdict='unknown'
        elif word!=ref[key] or len(word)>judge.MAX_DEPTH:
            verdict='wrong'
        else:
            cavecheck.check(*cases[key],*official[key],word)
            assert word=='-' or judge.replay(inputs[view][i],word)
            verdict='exact'
            good.add(key)
        raw.append([budget,view,name,key,code,word,cost,trials,calls,trace,verdict,int(verdict=='exact' and strict[view,key]==word)])
    solved[budget,view,name]=good
write('predictions.csv','budget view policy case branch word reads trials calls trace verdict generic_exact',raw)
summary=[]
for (budget,view,name),group in results.items():
    good=solved[budget,view,name]
    unknown=sum(v[1]=='?' for v in group.values())
    bad=len(group)-unknown-len(good)
    s=[budget,view,name,len(good),unknown,bad,sum(ref[k]=='-' for k in good),
       sum(strict[view,k]!='?' for k in good),sum(v[2] for v in group.values())]
    for control in ('0','124','167','g0'):
        b=solved[budget,view,control]
        s.extend((len(good-b),len(b-good)))
    s.append(sum(v[0]==policies[name][2] for v in group.values()) if name.startswith('g') else '')
    if name not in ('49','160','449'):
        summary.append(s)
        print(" ".join(map(str,s)).rstrip())
write('summary.csv','budget view policy exact unknown wrong negative generic_exact reads gain0 loss0 gain124 loss124 gain167 loss167 gain_g0 loss_g0 left',summary)
paired=[]
for budget in maps.BUDGETS:
    for name in policies:
        if name in ('49','160','449'): continue
        a,b=[results[budget,v,name] for v in inputs]
        x,y=[solved[budget,v,name] for v in inputs]
        flip={k for k in a if a[k][0]!=b[k][0]}
        differ={k for k in a if a[k][3:5]!=b[k][3:5]}
        paired.append([budget,name,len(x),len(y),len(x&y),len(y-x),len(x-y),len(flip),len(differ),
                       sum(a[k][2] for k in a),sum(b[k][2] for k in b),
                       sum(max(a[k][2],b[k][2]) for k in a),
                       ' '.join(sorted(y-x)),' '.join(sorted(x-y)),' '.join(sorted(flip))])
write('pairs.csv','budget policy orig edit64 both gain loss flips changed_trials_or_calls orig_reads edit_reads sum_pair_max_reads gains losses flipped_cases',paired)
ablations=[]
for budget in maps.BUDGETS:
    for view in inputs:
        assert results[budget,view,'g4']==results[budget,view,'449']
        assert results[budget,view,'g2']==results[budget,view,'124']
        assert results[budget,view,'g0']==results[budget,view,'g1']
        for post,pre in controls.items():
            a,b=[results[budget,view,j] for j in (pre,post)]
            x,y=[solved[budget,view,j] for j in (pre,post)]
            ablations.append([budget,view,pre,post,len(x),len(y),len(y-x),len(x-y),
                              sum(z[2] for z in a.values()),sum(z[2] for z in b.values()),
                              sum(ref[k]=='-' for k in y-x),sum(ref[k]=='-' for k in x-y),
                              ' '.join(sorted(y-x)),' '.join(sorted(x-y))])
write('ablation.csv','budget view base quotient base_exact quotient_exact gain loss base_reads quotient_reads neg_gains neg_losses gained lost',ablations)
assert not any(r[10]=='wrong' for r in raw)
