"""Reproduce input streams, closed-loop decisions and independent checks, ignoring clocks."""
from judge import *
import first,second,final,trial,audit

def compare(d, name):
    original=E/name
    new=d/name
    assert {p.name for p in original.iterdir()}=={p.name for p in new.iterdir()}
    for p in original.iterdir():
        if p.name.endswith('cost.csv'):continue
        q=new/p.name
        read=lambda path:gzip.decompress(path.read_bytes()) if path.suffix=='.gz' else path.read_bytes()
        assert read(p)==read(q),f'replay mismatch in {name}/{p.name}'
    print('MATCH',name,flush=True)

def replay(d):
    for key,options in [('base',[('nearest','tests/open43/simple.py','?'),('subset','tests/open43/subset.py','?')]),
        ('translate',[(m,'build/open-first','?' if m=='active' else m) for m in ('active','fixed','local')]),
        ('edits',[(m,'build/open-edit','?' if m=='mixed' else m) for m in ('duel','shift','words','fixed','mixed')])]:
        trial.pilot(d/key,options)
        compare(d,key)
    first.first(d/'first')
    compare(d,'first')
    gh=collect('GH')
    for key,solvers in [
        ('second',second.candidates()),
        ('pressure',{m:([BUILD/'open-pressure'],m) for m in ('rush','noBill','noGap','noDuel','main')}),
        ('control',{m:([BUILD/'open-control'],m) for m in ('bare','noBill','noGap','noDuel','rush')}),
        ('clean',{'ship':([BUILD/'goodboy-inquire'],'?')})]:
        evaluate(d/key,gh,solvers,False)
        compare(d,key)
    evaluate(d/'final',collect('IJK'),final.candidates())
    compare(d,'final')
    audit.audit(d/'audit')
    compare(d,'audit')
    import report,laws
    report.report(d/'analysis')
    compare(d,'analysis')
    laws.laws(d/'laws')
    compare(d,'laws')
    import exception,probe_mend,mend_eval
    for key,runner in [('exception',exception.test),('mend-dev',mend_eval.earlier),
                       ('mend-guard',probe_mend.devcases),('mend-test',mend_eval.later),
                       ('mend-summary',mend_eval.summarize)]:
        runner(d/key)
        compare(d,key)

if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions must be enabled')
    replay(Path(sys.argv[1]).resolve())
