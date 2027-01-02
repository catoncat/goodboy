"""Run inside the lab, after compiling driver.c. For development only."""
from collections import Counter
import os, subprocess as sp, sys
from pathlib import Path
def cases(path):
    lines=Path(path).read_text().splitlines(True)
    return [(''.join(lines[i:i+12]),''.join(lines[i:i+128])) for i in range(0,len(lines),128)]
def run(name,rows,db='-',save=None):
    args=['./trial',db]+([save] if save else [])
    proc=sp.Popen(args,stdin=sp.PIPE,stdout=sp.PIPE,text=True)
    total=Counter()
    for i,(query,full) in enumerate(rows,1):
        proc.stdin.write(query);proc.stdin.flush()
        term,work,us=proc.stdout.readline().split()
        if term=='?':status='none'
        else:
            r=sp.run(['./judge',term],input=full,text=True,stdout=sp.PIPE)
            status='pass' if r.returncode==0 else 'wrong'
        if save:
            proc.stdin.write(str(int(status=='pass'))+'\n');proc.stdin.flush()
        print(name,i,term,status,work,us,sep=',')
        total[status]+=1;total['work']+=int(work);total['us']+=int(us)
    proc.stdin.close();assert proc.wait()==0
    print(name,dict(total),file=sys.stderr)
if __name__=='__main__':
    if not Path('judge').exists():sp.run(['cc','-O2','judge.c','-o','judge'],check=True)
    sp.run(['cc','-std=c11','-O3','driver.c','-lm','-o','trial'],check=True)
    train=cases('course.txt');dev=cases('dev.txt')
    run('train',train,'-','end.db')
    run('empty',dev)
    run('learned',dev,'end.db')
