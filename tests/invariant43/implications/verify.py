"""Independent support proofs and direct replay. Use with run.sh."""
from collections import deque
from pathlib import Path
from subprocess import check_output
from sys import argv,path
from csv import writer

if not __debug__: raise RuntimeError('assertions required')
root,out,tools=map(Path,argv[1:])
src=root/'tests/experience43'
path.insert(0,str(src))
from judge import reference, replay, _world

def launch(tool,mode,lines,*args):
    inp='\n'.join(lines)+'\n'
    result=check_output([tools/tool,str(mode),*args],input=inp,text=True,timeout=90).splitlines()
    assert len(lines)==len(result)
    return [z.split() for z in result]

def closure(n,F,g):
    """Independent fixed point on sets of state pairs. Includes the empty word."""
    offsets={}
    for x in range(n):
        for y in range(x):
            if g[x]==g[y]==n: continue
            pairs={(x,y)}
            todo=[(x,y)]
            while todo:
                i,j=todo.pop()
                for f in F:
                    dest=f[i],f[j]
                    if dest not in pairs:
                        pairs.add(dest)
                        todo.append(dest)
            offsets[x,y]={j for i,j in pairs if i==g[x]}
            offsets[y,x]={i for i,j in pairs if j==g[y]}
    return offsets

def proof(h,g,mapping,n):
    # Iterate to fixed point from the candidate back to the original.
    known={i for i,y in enumerate(h) if y==g[i]<n}
    pending={i for i,y in enumerate(g) if y<n and i not in known}
    while pending:
        old=len(pending)
        for y in sorted(pending):
            possible=set(range(n))
            for x in known:
                possible.intersection_update(mapping[x,y])
            # Empty intersection proves that no word meets the retained constraints.
            if possible <= {g[y]}:
                pending.remove(y)
                known.add(y)
        if old==len(pending):return False
    return True

def check_completion(h,g,mapping,n):
    assert all(h[i]==g[i] for i in range(n) if g[i]<n)
    for y in range(n):
        if g[y]==n and h[y]<n:
            possible=set(range(n))
            for x in range(n):
                if g[x]<n:possible.intersection_update(mapping[x,y])
            assert possible=={h[y]}

def mismatch(F,g,h,n):
    # A deliberately invalid negative control. A differing word rejects
    # equivalence, a limit proves nothing. No interaction with the learner.
    idx=[i for i in range(n) if g[i]<n]
    tables=[bytes(f).ljust(256,b'\0') for f in F]
    src=bytes(idx)
    seen={src}
    q=deque([(src,'')])
    while q:
        z,s=q.popleft()
        if all(h[x]==n or h[x]==z[i] for i,x in enumerate(idx)) and any(g[x]!=z[i] for i,x in enumerate(idx)):
            return s or '_'
        if len(s)>=16 or len(seen)>20_000:return '?'
        for k,t in enumerate(tables):
            w=z.translate(t)
            if w not in seen:
                seen.add(w)
                q.append((w,s+chr(97+k)))
    return '='

with (out/'results.csv').open('w') as f,(out/'proofs.tsv').open('w') as p:
    wr=writer(f,lineterminator='\n')
    pt=writer(p,lineterminator='\n',delimiter='\t')
    wr.writerow('source policy variant correct read gain_vs_original_same_policy loss_vs_original_same_policy'.split())
    pt.writerow(['src','id','answer','allpair_reads','goals0','goals1','goals2','goals3','goals4_unsafe','mismatch_unsafe','probe_prep','probe_result','probe_search','probe_goals','old','old_reads','drop','drop_reads'])
    _,old,new,*_=map(int,(out/'memory.txt').read_text().split())
    for file in ['course','exam-c','exam-d']:
        lines=(src/(file+'.txt')).read_text().splitlines()
        original=launch('derive','rows',lines)
        probe=launch('derive','probe',lines)
        tasks=[[] for k in range(4)]
        refs=[]; audit=[];failed=0;queries=0;changes=[0]*4
        for idx,(line,r,z) in enumerate(zip(lines,original,probe),1):
            n,F,g=_world(line)
            assert len(r)==1+n*5
            variants=[list(map(int,r[1+i*n:1+(i+1)*n])) for i in range(5)]
            assert variants[0]==g
            small=list(map(int,z[5:]))
            ref=reference(line)
            assert ref!='?' and z[1] in ('?',ref)
            refs.append(ref)
            assert all(len(a)==n and all(0<=t<=n for t in a) for a in variants+[small])
            if any(a!=g for a in variants+[small]):
                mapping=closure(n,F,g)
                for a in variants[1:3]+[small]:
                    assert all(a[i] in (g[i],n) for i in range(n))
                    assert proof(a,g,mapping,n)
                check_completion(variants[3],g,mapping,n)
            disagree='=' if variants[4] in variants[:3] else mismatch(F,g,variants[4],n)
            failed+=disagree not in ('=','?');queries+=disagree=='?'
            for k,a in enumerate(variants[:4]):
                tasks[k].append(' '.join(line.split()[:-n]+list(map(str,a))))
                changes[k]+=a!=g
            audit.append([file,idx,ref,r[0],*[' '.join(map(str,a)) for a in variants],disagree,z[0],z[1],z[2],' '.join(z[5:])])
        print(file,'changes',changes,'parallel deletion rejected',failed,'uncertain',queries)
        for code in (old,new):
            results=[launch('ask',code,t,'50000') for t in tasks]
            for j,res in enumerate(results):
                for line,ref,z in zip(tasks[j],refs,res):
                    assert z[0] in ('?',ref) and int(z[1])<=50000
                    if z[0] not in ('?','-'): assert replay(line,z[0])
                wr.writerow([file,code,j,sum(r[0]!='?' for r in res),sum(int(r[1]) for r in res),sum(a[0]=='?' and b[0]!='?' for a,b in zip(results[0],res)),sum(a[0]!='?' and b[0]=='?' for a,b in zip(results[0],res))])
            if code==old:
                for l,a,b in zip(audit,results[0],results[1]):pt.writerow(l+a[:2]+b[:2])
