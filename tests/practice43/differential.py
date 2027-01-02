"""Differential check of all observation paths, including lowest-action ties.

Uses a public generated model. The oracle keeps separate world histories, even
when an implementation could merge them. No training data or learned names.
"""
if not __debug__:
    raise RuntimeError('run without Python -O')

import functools, json, os, random, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
KIT=Path(os.environ.get("GOODBOY_KIT",HERE.parents[1]/"build")).resolve()
MODEL=HERE/"random.boy"
ENTRY="""
fn main() -> int {
    each i in argc()-6u {
        let memory=arg(6u+i);
        var status=0;
        if memory=="old" { status=ap_start(false); }
        else { status=ap_guided(false,memory); }
        print("=== "+show(status));
    }
    return 0;
}
"""

def specs(ncases):
    rnd=random.Random(8193307)
    for i in range(ncases):
        size=rnd.randint(5,10); n=rnd.randint(2,min(size-1,6)); m=rnd.randint(3,8)
        t=rnd.randrange(3,13) if i%27 else rnd.choice([0,1,2,15])
        mode=i%4
        table=[]
        for s in range(size):
            moves=[]
            for a in range(m):
                cost=rnd.choice([0,1,1,1,2,2,3,4])
                dest=rnd.randrange(size)
                reply=0
                if a==0: # variable-cost observation with no change in some families
                    dest=s if mode!=2 else (s+rnd.randrange(2))%size
                    cost=rnd.randint(1,3)
                    reply=1 if mode==1 else 1+s%3
                elif a==1:
                    if mode==1: # observational aliases
                        reply=1+(s*3//size); dest=s
                    elif mode==2:
                        reply=rnd.randint(1,4)
                    else: # silent self loops can be the lowest-numbered optimal move
                        dest=s; cost=1+(s%2); reply=0
                elif a==2 and mode==0:
                    if s>=size-2:dest=size-1
                    else:dest=(s+1)%size
                    cost=1+(s%3==0)
                elif a==m-1 and mode==3: # a disconnected, goal-less component
                    reply=rnd.randint(0,3)
                elif a>2 and rnd.random()<0.19:reply=rnd.randint(0,2)
                if mode==3 and dest==size-1:dest=(s+1)%(size-1)
                moves.append((dest,cost,reply))
            table.append(moves)
        indices=list(range(m));rnd.shuffle(indices)
        if i%11==0:t=13
        table=[[row[a] for a in indices] for row in table]
        label=rnd.choice(['q','港','lit-','c"d','case\\','Ω:'])
        yield i,n,t,table,label

def oracle(n,t,table):
    # Expand unmerged histories; retain the exact answer-to-policy map.
    @functools.lru_cache(None)
    def solve(v):
        if all(s==len(table)-1 for s,_ in v):return 0,()
        if any(t==0 for _,t in v):return 65,None
        best=65
        choice=None
        for a in range(len(table[0])):
            groups={}
            for s,b in v:
                dest,dt,r=table[s][a]
                if not 1<=dt<=b:break
                groups.setdefault(r,[]).append((dest,b-dt))
            else:
                if 0 in groups and len(groups)>1:continue
                value=0; children=[]
                for reply,branch in groups.items():
                    score,plan=solve(tuple(branch))
                    value=max(value,score+int(reply!=0))
                    if value>=best:break
                    children.append((reply,plan))
                if value<best:
                    best=value; choice=(a,tuple(sorted(children)))
                    if best==0:break
        return best,choice
    result=solve(tuple((i,t) for i in range(n)))
    solve.cache_clear()
    return result

def norm(program,label):
    lines=[row.strip() for row in program.splitlines()]
    n=2
    def suffix():
        nonlocal n
        op=json.loads(lines[n][6:-2]);n+=1
        if op=='done':
            assert lines[n]=='return 0;';n+=1
            return ()
        kind,key=op.split(' ',1);assert key.startswith(label)
        action=int(key[len(label):])
        if kind=='do':return (action,((0,suffix()),))
        assert kind=='ask'
        assert lines[n]=='let answer = read_line();'
        assert lines[n+1]=='if eof() { return 2; }'
        n+=2
        choices=[]
        while lines[n].startswith('if answer == '):
            replies=[json.loads(x) for x in lines[n][13:-2].split(' || answer == ')]
            n+=1
            child=suffix()
            assert lines[n]=='}';n+=1
            for r in replies:
                assert r.startswith(label);choices.append((int(r[len(label):]),child))
        assert lines[n]=='return 2;';n+=1
        return (action,tuple(sorted(choices)))
    flow=suffix()
    assert n==len(lines)-1
    return int(lines[0].split()[5].rstrip(',')),flow


def check(count,recipes):
    cards=["old"]+["93"+("99%02d"%j)*7 for j in recipes]
    names=["old"]+[str(j) for j in recipes]
    stats=Counter()
    with tempfile.TemporaryDirectory(prefix="gb-proof-") as temp:
        target=Path(temp)
        shape=target/"shape.boy"
        app=target/"plans"
        lib=KIT/"action.boy"
        stubs=subprocess.check_output([KIT/"goodboy-cc","--experience-shape",lib,MODEL],text=True)
        shape.write_text(stubs+ENTRY)
        subprocess.run([KIT/"goodboy","release",app,lib,KIT/"experience.boy",shape,MODEL],check=True)
        for i,n,t,table,label in specs(count):
            raw="".join(str(x) for row in table for cell in row for x in cell)
            args=[str(n),str(len(table[0])),str(t),str(len(table)-1),raw,label]
            opt=oracle(n,t,table)
            stats["unsolved" if opt[0]==65 else "feasible"]+=1
            stats["one_or_more"]+=int(0<opt[0]<65)
            stats["two_or_more"]+=int(2<=opt[0]<65)
            text=subprocess.check_output([app,*args,*cards],text=True,timeout=15)
            chunks=text.split("=== ")
            assert len(chunks)==len(cards)+1,(i,args)
            program=chunks[0]
            original=program
            for j,tail in zip(names,chunks[1:]):
                code,program_next=tail.split("\n",1)
                assert code in ("0","3") and (code=="0")==bool(program),(i,j,code,args)
                got=norm(program,label) if program else (65,None)
                assert got==opt,(i,j,args,got,opt)
                if program!=original:stats["reordered_"+j]+=1
                program=program_next
            assert not program
    print("cases",count,"strategies",len(cards),"full policies matched",count*len(cards))
    print(dict(stats))

if __name__=="__main__":
    check(1500,[*range(20),*range(21,26)] if "--all" in sys.argv else (0,5,10,15))
