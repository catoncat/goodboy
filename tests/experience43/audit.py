"""Post-freeze ablations. Never change either the course or its selected order."""
from questions import execute, lines, verify, ROOT, DEST, LIMIT
from judge import reference
from collections import Counter
from subprocess import run
from tempfile import TemporaryDirectory
from pathlib import Path
import csv

def trace(row, order):
    n,m,*v=map(int,row.split())
    goal=v[n*m:]
    def features(i):
        dest=v[i:n*m:n]
        return (-dest.count(i),-len(set(dest)),i)
    ranking=list(range(n)) if not order else sorted(range(n),key=features)
    seen=set()
    while True:
        g=[x if j in seen else n for j,x in enumerate(goal)]
        s=reference(' '.join(map(str,[n,m]+v[:n*m]+g)))
        assert s not in ('-','?')
        for start in ranking:
            if goal[start]==n:continue
            end=start
            for a in ('' if s=='_' else s):
                end=v[(ord(a)-97)*n+end]
            if end!=goal[start]:
                print(s,'fails',start,'got',end,'needed',goal[start], 'self/diversity',*[-x for x in features(start)[:2]])
                assert start not in seen
                seen.add(start)
                break
        else:
            print(s,'passes all')
            return s
def main():
    rows=lines('unseen_c')+lines('unseen_d')
    answers=[reference(x) for x in rows]
    book=int((DEST/'memory.txt').read_text())
    # The recorded experiment learned the same two priorities in both regimes.
    assert book==68*82
    print('post-hoc reconstruction by independent constrained oracle')
    for k in (0,68):
        print('case C1 policy',k)
        assert trace(rows[0],k)==answers[0]
    with TemporaryDirectory() as tmp, (DEST/'ablation.csv').open('w') as file:
        exe=Path(tmp)/'ask'
        run([ROOT/'build/goodboy','release',exe,*sorted((ROOT/'tools/experience43/questions').glob('*.boy'))],check=True)
        writer=csv.writer(file,lineterminator='\n')
        writer.writerow('budget uniform_policy correct reads proposed first_word first_reads first_proposed'.split())
        policies=[k for k in range(81) if k<9 or (k%9 and (k//9+1)//2!=(k%9+1)//2)]
        for limit in [50_000,LIMIT]:
            all_out={}
            for k in policies:
                _,out=execute(exe,k*82,limit,rows)
                for q,a,r in zip(rows,answers,out):
                    verify(q,a,r,limit)
                all_out[k]=out
                summary=[limit,k,sum(r[0]!='?' for r in out),sum(int(r[1]) for r in out),sum(int(r[2]) for r in out),*out[0][:3]]
                writer.writerow(summary)
                if k in (0,5,7,52,68):
                    print('ablation',*summary)
            cold=all_out[0]; active=all_out[68]
            if limit==50_000:
                scores=Counter(sum(r[0]!='?' for r in out) for out in all_out.values())
                print('distribution over 57 possible uniform priorities',sorted(scores.items()))
                print('new answers',[(i+1,a[0],a[1]) for i,(c,a) in enumerate(zip(cold,active)) if c[0]=='?' and a[0]!='?'])
            else:
                print('highest penalties',sorted(((int(a[1])-int(c[1]),i+1,c[1],a[1])for i,(c,a) in enumerate(zip(cold,active))),reverse=True)[:4])
                for lo,hi,title in [(0,16,'relay'),(16,32,'alarm'),(32,44,'cleanup'),(44,len(cold),'listeners')]:
                    print(title,*[sum(int(r[1]) for r in data[lo:hi]) for data in (cold,active)])
if __name__=='__main__': main()
