"""Post-exam diagnostics only. Delete one *old* family at a time and refit.
All decisions come from Goodboy. Read-only accounting uses the cold runs.
"""
import csv, tempfile
from pathlib import Path
from train import G, run
from evaluate import groups, F, METRICS
from final import FINAL, EXTRA, CANDIDATES, metrics

def choose(memories):
    """Resolve 93 decisions on new models, without access to any exam outcomes."""
    assert all(len(m)==30 and m.isascii() and m.isdigit() and m[:2]=='93' for m in memories)
    answers={}
    lib=G.with_name('action.boy')
    with tempfile.TemporaryDirectory(prefix='gb-ablation-') as tmp:
        for name,model,cases in groups('final',FINAL):
            src=Path(tmp)/(name+'.boy')
            app=Path(tmp)/name
            stubs=run(G.with_name('goodboy-cc'),'--experience-shape',lib,model)
            src.write_text(stubs+'''
fn main() {
    let c=ap_new(problem());
    let root=ap_initial(c);
    while true {
        let m=read_line();
        if eof() { break; }
        print(show(ap_select(c,root,m)));
    }
}
''')
            run(G,'release',app,lib,G.with_name('experience.boy'),src,model)
            batch=''.join(m+'\n' for m in memories)
            for i,args in enumerate(cases):
                choices=list(map(int,run(app,*args,stdin=batch).splitlines()))
                assert len(choices)==len(memories) and all(k in CANDIDATES for k in choices)
                answers[name,i]=choices
    return answers

def load_costs(course):
    costs={}
    with (course/'trials.tsv').open() as f:
        for row in csv.DictReader(f,delimiter='\t'):
            key=(row['family'],int(row['index']))
            k=int(row['method'])
            assert row['exhausted']=='0' and k not in costs.setdefault(key,{})
            costs[key][k]=metrics([int(row[m]) for m in (*METRICS,*EXTRA)])
    assert len(costs)==106 and all(len(r)==26 for r in costs.values())
    return costs

def study(course):
    rows=(course/'course.txt').read_text().splitlines(keepends=True)
    batches={'none':rows}
    previous=0
    with (course/'growth.tsv').open() as f:
        for row in csv.DictReader(f,delimiter='\t'):
            boundary=int(row['count'])
            batches[row['after']]=rows[:previous]+rows[boundary:]
            previous=boundary
    assert previous==len(rows)==553
    memories=[]
    with tempfile.TemporaryDirectory(prefix='gb-remember-') as tmp:
        learn=Path(tmp)/'learn'
        run(G,'release',learn,G.with_name('remember.boy'))
        for batch in batches.values():
            memories.append(run(learn,stdin=''.join(batch)).strip())
    assert memories[0]==(course/'course.mem').read_text().strip()
    selected=choose(memories)
    costs=load_costs(course)
    assert costs.keys()==selected.keys()
    print('omitted remaining method_changes cost checks expansions real_steps final1 final2 final3 final4 memory')
    for j,(omit,batch) in enumerate(batches.items()):
        affected=sum(p[j]!=p[0] for p in selected.values())
        work=[costs[x][p[j]] for x,p in selected.items()]
        totals=[sum(col) for col in zip(*work)]
        per_family=[sum(costs[x][p[j]][0] for x,p in selected.items() if x[0]==name) for name in FINAL]
        if not j: assert totals==[1330541,1130777,65045,78720]
        print(omit,len(batch),affected,*totals,*per_family,memories[j])

if __name__=='__main__':
    study(F/'final')
