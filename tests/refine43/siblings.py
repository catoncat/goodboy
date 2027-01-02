"""Post-exam adversarial search. Same deadline and number of remaining actions."""
from collect import R, ROOT, T, run, examples
from exam import cases
from collections import Counter
from pathlib import Path
import tempfile,sys

def check(label,inputs,dest,memoryfile):
    memory=memoryfile.read_text()
    additions=[]; duplicated=[]
    blocks=(R/'probe/pairs.txt').read_text().split('end\n')[:-1]
    total=Counter()
    with tempfile.TemporaryDirectory(prefix='gb-neighbors-') as tmp:
        for name,model,params in inputs:
            binary=Path(tmp)/name
            run('sh',ROOT/'tools/refine43/siblings.sh',binary,model)
            for i,args in enumerate(params):
                old=total['inputs']
                total['inputs']+=1
                lines=run(binary,*args,stdin=memory).splitlines()
                if lines==['infeasible']:continue
                if lines[0].startswith('none'):
                    total['eligible']+=int(int(lines[0].split()[1])>=2)
                    continue
                total['eligible']+=1
                tag,q,time,keep,direction=lines[0].split()
                assert tag=='switch'
                _,a,f,g,k,u,v=lines[1].split()
                _,b,h,j,l,x,y=lines[2].split()
                assert k!=l and a!=b and a.count('1')==b.count('1')
                assert all(i=='0' or m==n=='1' for i,m,n in zip(keep,a,b))
                # u/v are k/l on a, x/y are l/k on b.
                if int(u)<int(v) and int(x)>int(y):winner=k
                elif int(u)>int(v) and int(x)<int(y):winner=l
                else:winner='neither'
                total['switch']+=1
                total['strictly_dominated']+=winner!='neither'
                print(name,i,'winner',winner,' '.join(lines[:3]))
                assert (len(lines)>3)==(winner!='neither')
                if len(lines)>3 and label=='study':
                    assert len(lines)==9 and lines[5]==blocks[old].splitlines()[2]
                    additions.append('\n'.join(lines[3:])+'\n')
                    duplicated.append(blocks[old]+'end\n')
    print(label,dict(total),flush=True)
    if label=='study' and dest:
        dest.mkdir(parents=True,exist_ok=True)
        (dest/'new.txt').write_text(''.join(additions))
        (dest/'replay.txt').write_text(''.join(duplicated))

if __name__=='__main__':
    dest=Path(sys.argv[1]) if len(sys.argv)>1 else None
    mem=Path(sys.argv[2]) if len(sys.argv)>2 else R/'probe/paired.mem'
    check('study',[*examples(),*sorted(cases(T/'held'))],dest,mem)
    check('sealed',sorted(cases(T/'sealed')),None,mem)
