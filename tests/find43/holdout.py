"""Verify actual release output on independently authored, previously sealed domains."""
from pathlib import Path
from collections import Counter
import csv, gzip, hashlib, json, math, re, runpy, sys, tempfile
from study import INPUT, GB, policies, command, parse

BASE = 'fkpir'
VARIANTS = 'a b c d e f k p i r ir pir kpir fpir fkpir abcdefkpir fkpir-once fkpir-passive'.split()

def check(dst, group):
    tasks = runpy.run_path(str(INPUT / group / 'hidden.py'))['tasks']()
    assert len(tasks) == {'blind':48, 'future':24}[group]
    defs, main, want, unique = [], [], bytearray(), set()
    for i, (family, dims, code, expected) in enumerate(tasks):
        assert len(expected) == math.prod(dims)
        assert tuple(expected) not in unique
        unique.add(tuple(expected))
        label = family + '_' + str(i)
        fname = f'task{i}'
        assert len(re.findall(r'discover\s+fn\s+target\b',code)) == 1
        defs.append((label, re.sub(r'\btarget\b', fname, code)))
        args = [f'axis{j}' for j in range(len(dims))]
        outer = ''.join(f'each {v} in {n}u {{ ' for v,n in zip(args, dims))
        main.append(outer + f'print(show({fname}({",".join(args)})));'+' }'*len(args))
        want.extend(''.join(f'{n}\n' for n in expected).encode())
    folder = dst / group
    policies(folder, defs, VARIANTS)
    names=[k for k,s in defs]
    with (folder/'scores.csv').open() as f:
        control = [[r['task'],*map(int,list(r.values())[2:])] for r in csv.DictReader(f) if r['policy']==BASE]
    summary = {'tasks':len(tasks),'readings':want.count(b'\n'),'expected_sha256':hashlib.sha256(want).hexdigest()}
    with tempfile.TemporaryDirectory() as tmp:
        app = Path(tmp)/'test.boy'
        app.write_text('\n'.join(s for k,s in defs)+'\nfn main(){\n'+'\n'.join(main)+'\n}\n')
        for key,flags in [('source',['--discovery=source']),('product',[])]:
            exe = Path(tmp)/key
            p = command([GB,'release',exe,'--explain',*flags,app])
            got = command([exe]).stdout
            (folder/(key+'.log.gz')).write_bytes(gzip.compress(p.stderr,mtime=0))
            if got!=want:
                raise AssertionError((key, group,len(got),len(want),next((i for i,(a,b) in enumerate(zip(got,want)) if a!=b),-1)))
            summary[key+'_sha256']=hashlib.sha256(got).hexdigest()
            if key=='product':
                rows = list(parse(p.stderr.decode(),names))
                assert rows==control
                summary['verified']=sum(r[2] for r in rows)
                summary['adopted']=sum(r[6] for r in rows)
                summary['adopted_after_refutation']=sum(r[6] and r[3]>0 for r in rows)
                summary['by_family']=dict(Counter(tasks[i][0] for i,r in enumerate(rows) if r[6]))
    (folder/'answers.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(group,summary,flush=True)

if __name__=='__main__':
    root=Path(sys.argv[1])
    root.mkdir()
    for group in ('blind','future'):check(root,group)
