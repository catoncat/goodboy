"""Development cross-validation of the native cost report, learner and plans.

Five folds interleave generated items. Four folds each hold out one generating
mechanism. Fit the static comparison on the exact same training rows as the
tree. Score every item once per split, then run both learned programs through
the independent full-policy oracle. The global fixed result is retrospective.
"""
from differential import *
from collections import defaultdict
from dataclasses import dataclass
@dataclass
class Sample:
    i:int
    args:list
    card:str
    x:list
    metrics:list
    cost:list

def make(tmp):
    lib=KIT/'action.boy'
    shape=tmp/'test.boy'
    body=subprocess.check_output([KIT/'goodboy-cc','--experience-shape',lib,MODEL],text=True)
    shape.write_text(body+"""
fn main() -> int {
    if argc()==6u {
        let ok=ap_train(false,93u);
        if ok!=0 { return ok; }
        return ap_train(true,93u);
    }
    each i in argc()-6u {
        let card=arg(6u+i);
        let c=ap_new(problem());
        print(show(ap_select(c,ap_initial(c),card)));
        let status=ap_guided(false,card);
        print("=== "+show(status));
    }
    return 0;
}
""")
    subprocess.run([KIT/'goodboy','release',tmp/'run',lib,KIT/'experience.boy',shape,MODEL],check=True)
    subprocess.run([KIT/'goodboy','release',tmp/'learn',KIT/'remember.boy'],check=True)

def collect(tmp):
    samples=[]
    for i,n,t,table,label in specs(1500):
        raw="".join(str(x) for row in table for cell in row for x in cell)
        args=[str(n),str(len(table[0])),str(t),str(len(table)-1),raw,label]
        data=subprocess.check_output([tmp/'run',*args],text=True,timeout=15).splitlines()
        assert len(data)==27
        tag,*values=map(int,data[0].split()); assert tag==93 and len(values)==30
        x=values[:5]
        scores=[list(map(int,line.split())) for line in data[1:]]
        costs=[]
        for j,fields in enumerate(scores):
            k,res,vis,exp,step,nodes,work,ranks,hits,seed,fs,fv,fc,rs,rv=fields
            assert j==k and res!=66 and exp>=fs+rs and vis>=fv+rv and step>=fc
            loss=vis+step+exp+ranks+hits+seed
            costs.append(loss)
        assert costs[:20]+costs[21:]==values[5:]
        samples.append(Sample(i,args,data[0]+'\n',x,scores,costs))
    return samples

def decide(card,x):
    node=0
    while True:
        k=2+node*4
        f=int(card[k:k+2]);n=int(card[k+2:k+4])
        if f==99:return n
        node=2*node+1+int(x[f]>n)

def totals(inputs,policy):
    counters=Counter()
    for r in inputs:
        j=policy(r); _,_,vis,exp,step,nodes,work,ranks,hits,seed,*_=r.metrics[j]
        counters.update(loss=r.cost[j],visits=vis,expansions=exp,steps=step,work=work,rank=ranks,hits=hits,seeds=seed)
    return counters

def main():
    with tempfile.TemporaryDirectory(prefix="gb-flight-") as temp:
        tmp=Path(temp);make(tmp)
        rows=collect(tmp)
        records=defaultdict(list)
        choices=[*range(20),*range(21,26)]
        def best(data):
            return min(choices,key=lambda j:sum(r.cost[j] for r in data))
        fixed=best(rows)
        print('best fixed after seeing all',fixed,dict(totals(rows,lambda r:fixed)),flush=True)
        for folds in [5,4]:
            for k in range(folds):
                train=[r for r in rows if r.i%folds!=k]
                test=[r for r in rows if r.i%folds==k]
                card=subprocess.check_output([tmp/'learn'],input=''.join(r.card for r in train),text=True).strip()
                static=best(train)
                for r in test:records[r.i].append((card,static,decide(card,r.x)))
                print('fold',folds,k,'fixed',static,'card',card)
            idx=0 if folds==5 else 1
            def f(r):return records[r.i][idx][1]
            def g(r):return records[r.i][idx][2]
            print(folds,'fixed',dict(totals(rows,f)))
            print(folds,'learned',dict(totals(rows,g)))
            print(folds,'selected',dict(Counter(g(r) for r in rows)))
            print(folds,'comparison',dict(Counter('less' if r.cost[g(r)]<r.cost[f(r)] else 'more' if r.cost[g(r)]>r.cost[f(r)] else 'same' for r in rows)),flush=True)
        for r,(i,n,t,table,label) in zip(rows,specs(1500)):
            cards=records[i]; expected=oracle(n,t,table)
            text=subprocess.check_output([tmp/'run',*r.args,*(x[0] for x in cards)],text=True,timeout=15)
            for _,_,choice in cards:
                actual,text=text.split('\n',1);program,text=text.split('=== ',1);code,text=text.split('\n',1)
                assert int(actual)==choice and code in ('0','3')
                assert (code=='0')==bool(program)
                assert (norm(program,label) if code=='0' else (65,None))==expected
            assert not text
        print('native guided policies and selector matched both folds for all 1500 cases')
if __name__=='__main__':main()
