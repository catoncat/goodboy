"""Run from repository root. Only the Goodboy executable learns and solves."""
from pathlib import Path
from subprocess import run, check_output
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns
import csv, sys, hashlib
from course import data
from judge import replay, reference

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DEST=ROOT/'evidence/experience43'
GB=ROOT/'build/goodboy'
FILES=sorted((ROOT/'tools/experience43').glob('*.boy'))
def text(rows): return ''.join(line+'\n' for line in rows)
def invoke(exe,mode,prefix,raw):
    payload=prefix+raw
    start=perf_counter_ns()
    result=check_output([exe,str(mode)],text=True,input=payload,timeout=45)
    return perf_counter_ns()-start,result.splitlines()
def book(keys): return ' '.join([str(len(keys))]+keys)+'\n'
def build(exe):
    start=perf_counter_ns()
    run([GB,'release',exe,*FILES],check=True,timeout=40)
    return perf_counter_ns()-start
def train(exe):
    choices={}
    with (DEST/'lessons.tsv').open('w') as out:
        print('seen','schedule','used','training_cells','laws','fit_ns','laws_ns',sep='\t',file=out)
        for n in (1,10,50,100):
            raw=text(data()[:n])
            fitting,result=invoke(exe,5,'',raw)
            learning,rels=invoke(exe,1,'',raw)
            mask,loss,cost,used=result[0].split()
            keys=[x.split()[0] for x in rels[:8]]
            print(n,mask,used,cost,','.join(keys),fitting,learning,sep='\t',file=out)
            choices[n]=(mask+'\n',book(keys))
            if n==100:
                (DEST/'course.learned').write_text(text(rels))
                (DEST/'memory.txt').write_text(mask+'\n'+book(keys))
    return choices
def configs(c):
    s,b=c[100]
    return {'cold':(0,''),'online':(3,''),'counter':(7,'255\n'),'fixed6':(6,'32\n'),
            'equations':(2,b),'online_eq':(4,b),'schedule':(6,s),'with_feedback':(7,s),
            'one':(8,''.join(c[1])),'ten':(8,''.join(c[10])),'fifty':(8,''.join(c[50])),
            'trained':(8,s+b)}
def test(exe,label,rows,banks):
    raw=text(rows)
    print(label,len(rows),hashlib.sha256(raw.encode()).hexdigest(),flush=True)
    truth=[reference(q) for q in rows]
    attempts={}; times={k:[] for k in banks}
    modes=list(banks)
    for r in range(5):
        j=(5*r)%len(modes)
        for name in modes[j:]+modes[:j]:
            ms,result=invoke(exe,*banks[name],raw)
            times[name].append(ms)
            if name in attempts:
                assert attempts[name]==result
                continue
            assert len(result)==len(truth)
            for i,(line,ans,s) in enumerate(zip(rows,truth,result)):
                word=s.split()[0]
                if word not in ('?','-'):
                    assert replay(line,word),(label,i,name,word,'invalid')
                if ans!='?':
                    assert ans==word,(label,i,name,word,ans)
            attempts[name]=result
    with (DEST/(label+'.csv')).open('w') as out:
        wr=csv.writer(out,lineterminator='\n')
        wr.writerow(['case','method','reference','word','tried','skipped','built','cells','verification','total','checked_or_searches','rejected_or_retries'])
        for name,results in attempts.items():
            for i,line in enumerate(results):
                word,*c=line.split()
                t,d,a,b,u,v=map(int,c)
                wr.writerow([i,name,truth[i],word,t,d,t-d,a,b,a+b,u,v])
    print('certified',sum(x!='?' for x in truth),'unresolved',truth.count('?'))
    def score(name):
        return [list(map(int,line.split()[1:])) for i,line in enumerate(attempts[name]) if truth[i]!='?']
    base=[x[2]+x[3] for x in score('online')]
    print('method vectors cells wins losses median_ms samples_ns')
    for name in modes:
        nums=score(name)
        col=[x[2]+x[3] for x in nums]
        print(name,sum(x[0]-x[1] for x in nums),sum(col),sum(a<b for a,b in zip(col,base)),
              sum(a>b for a,b in zip(col,base)),round(median(times[name])/1e6,3),','.join(map(str,times[name])),flush=True)
def main():
    DEST.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory() as tmp:
        exe=Path(tmp)/'ex'
        print('build_ns',build(exe),'exe_bytes',exe.stat().st_size)
        invoke(exe,0,'','2 2 0 1 1 0 0 1\n')
        settings=configs(train(exe))
        test(exe,'development',data()[100:],settings)
        if '--sealed' in sys.argv:
            for label in ('unseen_a','unseen_b'):
                inputs=check_output([sys.executable,'-B',HERE/label/'make.py'],text=True,timeout=45)
                test(exe,label,inputs.strip().splitlines(),settings)
if __name__=='__main__': main()
