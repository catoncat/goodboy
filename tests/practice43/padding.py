"""Stress test a frozen memory by appending permanently blocked actions.
No actions, states or answers are renamed. Nothing here updates the learner.
"""
from pathlib import Path
import tempfile
from evaluate import F, G, groups, report, run
from final import metrics

def padded(source,n):
    if not n: return source
    original='Problem(24u,6u,'
    assert source.count(original)==1
    source=source.replace(original,'Problem(24u,'+str(6+n)+'u,')
    for decl,guard in [('fn label(a:u32) -> str {','return "off-"+show(a);'),
                       ('fn step(s:State,a:u32) -> Move {','return blocked(s);')]:
        assert source.count(decl)==1
        source=source.replace(decl,decl+'\n    if a>=6u { '+guard+' }')
    return source

def verify(folder,model,cases,card):
    lib=G.with_name('action.boy')
    shape=run(G.with_name('goodboy-cc'),'--experience-shape',lib,model)
    src=folder/'entry.boy'
    src.write_text(shape+'fn main() -> int { return ap_guided(false,"'+card+'"); }\n')
    app=folder/'emit'
    run(G,'release',app,lib,G.with_name('experience.boy'),src,model)
    return [run(app,*args,allow=(0,3)) for args in cases]

def main():
    card=(F/'final/course.mem').read_text().strip()
    name,model,cases=next(groups('final',['final2']))
    print('buttons method cost inspections expansions step_calls')
    with tempfile.TemporaryDirectory(prefix='gb-padding-') as tmp:
        for extra in (0,1,2):
            folder=Path(tmp)/str(extra)
            folder.mkdir()
            src=folder/'model.boy'
            src.write_text(padded(model.read_text(),extra))
            rows=list(report(folder,name,src,cases,[card],93))
            assert len(rows)==24 and not any(r[5] for r in rows)
            answers=[r[3] for r in rows]
            plans=verify(folder,src,cases,card)
            assert [bool(p) for p in plans]==[a!=65 for a in answers]
            if extra==0: baseline=(answers,plans)
            assert (answers,plans)==baseline
            picks={r[2][0] for r in rows}
            assert len(picks)==1
            chosen=picks.pop()
            for method in (15,21):
                vals=[metrics(r[-1][method]) for r in rows]
                print(6+extra,method,*map(sum,zip(*vals)),'chosen' if method==chosen else 'control')
    print('All 24 outcomes identical, including the text of all 18 policies.')
if __name__=='__main__': main()
