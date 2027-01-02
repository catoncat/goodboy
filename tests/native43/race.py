"""Isolated external scoring. Only the 12 visible triples reach a contestant."""
from pathlib import Path
from subprocess import run, PIPE
import argparse, csv, os, resource, time
ROOT = Path(__file__).resolve().parents[2]
TEST = ROOT/'tests/native43'
P = argparse.ArgumentParser()
P.add_argument('dir', type=Path)
P.add_argument('--db',type=Path,required=True)
P.add_argument('--network',type=Path,help='Python in the separate reference venv')
P.add_argument('--scores',type=Path,help='Replay ten log probabilities per task')
P.add_argument('--make-only',action='store_true')
args=P.parse_args()
dest=args.dir.resolve()
dest.mkdir(exist_ok=True)
assert not list(dest.iterdir())
env={k:v for k,v in os.environ.items() if not k.startswith('GOODBOY_')}
for app in ('judge','imagine','exams','outside'):
    run(['cc','-std=c11','-O2',TEST/(app+'.c'),'-o',dest/app],check=True)
tasks=[]
for bank,ids in [('exams',range(101,117)),('outside',range(201,213)),('imagine',range(301,365))]:
    for i in ids:
        spec=[str(i),str(849221+i)] if bank!='imagine' else [args.db,str(924815+i-300)]
        raw=run([dest/bank,*spec],stdout=PIPE,check=True).stdout
        assert len(raw.splitlines())==128
        visible=b''.join(raw.splitlines(True)[:12])
        tasks.append((i,bank,visible,raw))
        (dest/f'{i}.txt').write_bytes(raw)
batch=b''.join(t[2] for t in tasks)
(dest/'batch.in').write_bytes(batch)
if args.make_only: raise SystemExit()
if args.network:
    env.pop('PYTHONPATH',None)
    env.update(PYTHONHASHSEED='0',PYTHONNOUSERSITE='1')
    out=run([args.network,'-B',TEST/'reference/dream.py','rank',ROOT/'evidence/native43/reference/model.pt','--leaves'],
            input=batch,env=env,stdout=PIPE,stderr=PIPE)
    (dest/'neural.log').write_bytes(out.stderr)
    out.check_returncode()
    (dest/'prior.txt').write_bytes(out.stdout)
elif args.scores:
    (dest/'prior.txt').write_bytes(args.scores.read_bytes())
else: raise SystemExit('provide --scores or --network')
prior=(dest/'prior.txt').read_text().splitlines()
assert len(prior)==len(tasks) and all(len(t.split())==10 for t in prior)
gb=ROOT/'build/goodboy'
methods=['none','fifo','equal','cosine','dclog','dcmean','short']
built={}
with (dest/'race.csv').open('w') as f:
    writer=csv.writer(f,lineterminator='\n')
    writer.writerow('id,bank,mode,result,prefix,attempts,distinct,cpu_us,wall_us,active,counterexample'.split(','))
    for j,(i,bank,visible,raw) in enumerate(tasks):
        for mode in methods[j%len(methods):]+methods[:j%len(methods)]:
            cfg=env.copy()
            if mode!='none':cfg['GOODBOY_GUIDE']=mode
            if mode.startswith('dc'):cfg['GOODBOY_PRIOR']=prior[j]
            src=dest/f'{i}-{mode}.boy'
            start=time.perf_counter_ns()
            r=run([gb,'induce','grow',args.db,src],input=visible,env=cfg,stdout=PIPE,check=True)
            wall=(time.perf_counter_ns()-start)//1000
            expr,tries,terms,cpu,active=r.stdout.decode().split()
            status='none'; counter=''
            if expr!='?':
                v=run([dest/'judge',expr],input=raw,stdout=PIPE)
                if v.returncode==1:status='wrong';counter=v.stdout.decode().strip()
                elif v.returncode==0:
                    status='pass'
                    code=src.read_bytes()
                    if code not in built:
                        exe=dest/f'exe{len(built)}'
                        run([gb,'build',exe,src],env=env,check=True)
                        built[code]=exe
                    rows=[row.split() for row in raw.splitlines()]
                    inputs=b''.join(x+b'\n'+y+b'\n' for x,y,_ in rows)
                    answer=run([built[code]],input=inputs,stdout=PIPE,check=True).stdout.splitlines()
                    if answer!=[z for _,_,z in rows]:raise AssertionError(src)
                else:raise AssertionError(expr)
            writer.writerow((i,bank,mode,status,expr,tries,terms,cpu,wall,active,counter))
        f.flush()
print(len(tasks),'tasks,',len(built),'unique passing programs compiled')
