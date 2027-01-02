"""Frozen same-executable comparison. Python supplies tasks and checks results."""
from pathlib import Path
from statistics import median
from subprocess import check_output,run
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from hashlib import sha256
from collections import Counter
import sys,csv
from judge import reference,replay
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DEST=ROOT/'evidence/experience43/questions'
LIMIT=2_000_000
def lines(name):
    raw=check_output([sys.executable,'-B',HERE/name/'make.py'],text=True,timeout=45)
    rows=raw.strip().splitlines()
    print(name, len(rows), sha256(raw.encode()).hexdigest(),flush=True)
    return rows
def execute(exe,code,budget,rows):
    text='\n'.join(rows)+'\n'
    start=perf_counter_ns()
    raw=check_output([exe,str(code),str(budget)],input=text,text=True,timeout=90)
    elapsed=perf_counter_ns()-start
    results=[row.split() for row in raw.splitlines()]
    assert len(results)==len(rows)
    return elapsed,results
def verify(row,answer,out,budget):
    word,cost,tried,calls=out
    assert int(cost)<=budget and len(out)==4
    assert answer!='?',(row,'unscored oracle')
    assert word=='?' or word==answer,(answer,word)
    if word not in ('?','-'):assert replay(row,word)
def experiment(exe):
    rows=lines('course_independent')
    assert len(rows)==100
    # Warm the loader with an unrelated identity, in a separate process.
    execute(exe,0,LIMIT,['2 2 0 1 1 0 0 1'])
    elapsed,records=execute(exe,'train',LIMIT,rows)
    # The next world never enters training. The only surviving state is
    # the policy ID on line 100. Intermediate copies use the same protocol.
    (DEST/'course.tsv').write_text(''.join('\t'.join(r)+'\n' for r in records))
    for row,out in zip(rows,records):
        verify(row,reference(row),out[3:],LIMIT)
    print('train_ns',elapsed, 'table_reads',sum(int(rec[1]) for rec in records),
          'solved_before_update',sum(rec[3]!='?' for rec in records))
    policies={0:0,**{n:int(records[n-1][0]) for n in (10,50,100)}}
    (DEST/'memory.txt').write_text(str(policies[100])+'\n')
    print('policies',policies,'order_code_by_regime',policies[100]%81,policies[100]//81)
    before=set(rows)
    for tag in ('unseen_c','unseen_d'):
        rows=lines(tag)
        assert not before.intersection(rows), 'verbatim duplicate'
        before.update(rows)
        answers=[reference(row) for row in rows]
        print('answers',len(answers),'impossible',answers.count('-'))
        with (DEST/(tag+'.csv')).open('w') as dst:
            wr=csv.writer(dst,lineterminator='\n')
            wr.writerow('case budget seen code oracle word reads proposed searches'.split())
            for cap in (50_000,LIMIT):
                stats={};times={k:[] for k in policies}
                for r in range(5):
                    order=list(policies)
                    if r%2:order.reverse()
                    for k in order:
                        ns,res=execute(exe,policies[k],cap,rows)
                        times[k].append(ns)
                        if k in stats:
                            assert stats[k]==res
                            continue
                        stats[k]=res
                        for i,(task,ref,record) in enumerate(zip(rows,answers,res)):
                            verify(task,ref,record,cap)
                            wr.writerow([i+1,cap,k,policies[k],ref,*record])
                for k in policies:
                    results=stats[k]; cold=stats[0]
                    pair=list(zip(cold,results))
                    common=[(a,b) for a,b in pair if '?' not in (a[0],b[0])]
                    print('cap',cap,'seen',k,'verified',sum(row[0]!='?' for row in results),
                          'gain',sum(a[0]=='?' and b[0]!='?' for a,b in pair),
                          'lost',sum(a[0]!='?' and b[0]=='?' for a,b in pair),
                          'common',len(common),'common_reads',*(sum(int(x[i][1]) for x in common) for i in (0,1)),
                          'fewer',sum(int(b[1])<int(a[1]) for a,b in common),
                          'more',sum(int(b[1])>int(a[1]) for a,b in common),
                          'all_proposals',sum(int(row[2]) for row in results),
                          'median_ms',round(median(times[k])/1e6,3),'times_ns',*times[k])
                print('first',cap,answers[0],stats[0][0],stats[100][0])
if __name__=='__main__':
    DEST.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory() as tmp:
        exe=Path(tmp)/'ask'
        start=perf_counter_ns()
        run([ROOT/'build/goodboy','release',exe,*sorted((ROOT/'tools/experience43/questions').glob('*.boy'))],check=True)
        print('build_ns',perf_counter_ns()-start,'bytes',exe.stat().st_size,flush=True)
        experiment(exe)
