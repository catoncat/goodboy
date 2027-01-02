from judge import *
import dev
def pilot(d,paths):
    evaluate(d,dev.cases(),{name:([Path(path).resolve()],mode) if not path.endswith('.py') else (pw(path),'?') for name,path,mode in paths})
    rows=list(csv.DictReader(gzip.open(d/'trace.csv.gz','rt')))
    for a,_,_ in paths:
        print(a,'24 48 96')
        for k in sorted({r['family'] for r in rows}):
            print(k,[sum(int(r['exact']) for r in rows if r['method']==a and r['family']==k and int(r['step'])==n) for n in STAGES])
if __name__=='__main__':
    pilot(Path(sys.argv[1]),[x.split(',') for x in sys.argv[2:]])
