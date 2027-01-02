"""Post-hoc symbol renaming. Same words, same rules, no new training or selection."""
import csv, random
from questions import ROOT, DEST, lines, execute, verify
from judge import reference
from subprocess import run
from tempfile import TemporaryDirectory
from pathlib import Path

def rename(line,rng):
    n,m,*src=map(int,line.split())
    p=rng.sample(range(n),n)+[n]
    out=[0]*len(src)
    for a in range(m+1):  # include the target, preserve the wildcard n
        for i in range(n):
            out[a*n+p[i]]=p[src[a*n+i]]
    return ' '.join(map(str,[n,m]+out))
def main():
    rows=lines('unseen_c')+lines('unseen_d')
    keys=[reference(q) for q in rows]
    code=int((DEST/'memory.txt').read_text())
    with TemporaryDirectory() as tmp,(DEST/'renamed.csv').open('w') as f:
        exe=Path(tmp)/'ask'
        run([ROOT/'build/goodboy','release',exe,*sorted((ROOT/'tools/experience43/questions').glob('*.boy'))],check=True)
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow(['copy','case','expected','cold','learned','cold_reads','learned_reads'])
        rng=random.Random(20270102)
        for t in range(16):
            tests=[rename(line,rng) for line in rows]
            results=[execute(exe,mem,50_000,tests)[1] for mem in (0,code)]
            for i,(line,answer,a,b) in enumerate(zip(tests,keys,*results)):
                verify(line,answer,a,50_000)
                verify(line,answer,b,50_000)
                wr.writerow([t+1,i+1,answer,a[0],b[0],a[1],b[1]])
    rows=list(csv.DictReader((DEST/'renamed.csv').open()))
    for name,low,high in [('first',1,1),('relay',1,16),('alarm',17,32),('cleanup',33,44),('listeners',45,58),('all',1,58)]:
        cases=[x for x in rows if low<=int(x['case'])<=high]
        print(name,len(cases),'solved',sum(x['cold']!='?' for x in cases),sum(x['learned']!='?' for x in cases),
              'gain',sum(x['cold']=='?' and x['learned']!='?' for x in cases),
              'lost',sum(x['cold']!='?' and x['learned']=='?' for x in cases),
              'reads',sum(int(x['cold_reads']) for x in cases),sum(int(x['learned_reads']) for x in cases))
    print('net by copy',[sum((x['learned']!='?')-(x['cold']!='?') for x in rows if int(x['copy'])==j) for j in range(1,17)])
if __name__=='__main__':main()
