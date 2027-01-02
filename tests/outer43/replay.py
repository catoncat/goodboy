"""Offline replay. A new output directory is required. Timings are never golden."""
from pathlib import Path
import csv,hashlib,subprocess as sp,sys
from judge import T,E,worlds,evaluate
def compare(a,b):
    def rows(path):
        ignored={'cpu_us','elapsed_cpu_us','elapsed_ms','wall_ms'}
        return [{k:v for k,v in r.items() if k not in ignored}for r in csv.DictReader(path.open())]
    l=rows(a);r=rows(b)
    assert len(l)==len(r),(a,len(l),len(r))
    for j,(x,y) in enumerate(zip(l,r)):
        if x!=y:raise AssertionError((a,j,x,y))
def replay(d):
    d.mkdir()
    def check():
        for f in ('plan','sources','transfer','measure-plan','ruler','last'):
            sp.run(['shasum','-a','256','-c',E/(f+'.sha256')],cwd=T.parents[1],check=True)
        for f in (E/'authors').iterdir():
            if f.is_dir():sp.run(['shasum','-a','256','-c','freeze.sha256'],cwd=f,check=True)
        for source,agent in [('evolve.py','X'),('extend.py','Y')]:
            assert sp.check_output([sys.executable,'-B',T/source])==(E/f'agents/{agent}/agent.py').read_bytes()
    check()
    def run(name,*args):sp.run([sys.executable,'-B',T/name,*args],check=True)
    evaluate(d/'first')
    evaluate(d/'revised','X')
    run('transfer.py',d/'transfer')
    sp.run([sys.executable,'-B','-c','import transfer,sys; from pathlib import Path; transfer.judge.evaluate(Path(sys.argv[1]),"Y")',d/'late'],cwd=T,check=True)
    run('final.py',d/'final')
    for folder in ('first','revised','transfer','late','final'):
        at=E if folder=='first' else E/folder
        for filename in ['routes.csv','hypotheses.csv','cost.csv']:
            compare(d/folder/filename,at/filename)
    run('measure.py',d/'scale-dev');run('measure.py',d/'scale-blind','blind')
    run('second.py',d/'scale3','W');run('second.py',d/'scale-last','Z')
    for folder in ('scale-dev','scale-blind','scale3','scale-last'):
        compare(d/folder/'scores.csv',E/folder/'scores.csv')
    run('verify.py',d/'verification')
    for fn in ('XS2.json','YV0.json'):
        assert (d/'verification'/fn).read_bytes()==(E/'verification'/fn).read_bytes()
    compare(d/'verification/no_discovery.csv',E/'verification/no_discovery.csv')
    print('Verified new worlds, coordinates, inverse plans, routes, wrong answers and abstentions')
if __name__=='__main__':replay(Path(sys.argv[1]).resolve())
