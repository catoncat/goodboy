"""Compare the expression-only revision to the search-plan revision on the same source."""
from pathlib import Path
import sys, csv, re, json, gzip, hashlib, tempfile, runpy, math, collections
from study import INPUT, GB, command

def check(folder,group):
    tasks=runpy.run_path(str(INPUT/group/'hidden.py'))['tasks']()
    assert len(tasks)=={'blind':48,'future':24,'additional':12}[group]
    dest=folder/group;dest.mkdir()
    lines=[];calls=[];want=bytearray();names=[];unique=set()
    for i,(family,dims,code,expect) in enumerate(tasks):
        assert len(expect)==math.prod(dims) and tuple(expect) not in unique
        unique.add(tuple(expect))
        name=f'task{i}'
        names.append(family+'_'+str(i))
        lines.append(re.sub(r'\btarget\b',name,code))
        args=[f'a{j}' for j in range(len(dims))]
        calls.append(''.join(f'each {x} in {n}u {{' for x,n in zip(args,dims))+
                     f'print(show({name}({",".join(args)})));'+'}'*len(args))
        want.extend(''.join(f'{v}\n' for v in expect).encode())
    path=dest/'test.boy'
    path.write_text('\n'.join(lines+['fn main() {',*calls,'}'])+'\n')
    rows=[];proof={'tasks':len(tasks),'readings':want.count(b'\n'),'oracle':hashlib.sha256(want).hexdigest()}
    with tempfile.TemporaryDirectory() as tmp:
        for mode in ['source','once','basic','auto']:
            flags=[] if mode=='auto' else ['--discovery='+mode]
            exe=Path(tmp)/mode
            p=command([GB,'release',exe,'--explain',*flags,path])
            (dest/(mode+'.log.gz')).write_bytes(gzip.compress(p.stderr,mtime=0))
            out=command([exe]).stdout
            assert out==want,(group,mode,'incorrect output')
            proof[mode]=hashlib.sha256(out).hexdigest()
            blocks=p.stderr.decode().split('discover ')[1:]
            assert len(blocks)==len(tasks)
            kinds=collections.Counter()
            for i,r in enumerate(blocks):
                assert r.startswith('task%d:'%i)
                size=len(tasks[i][3])
                tag='source';old=new=''
                v=re.search(r'install search (\w+) verified=(\d+)/(\d+) predicate_calls=(\d+)/(\d+)',r)
                if 'install verified expression' in r:
                    assert f'verified {size}/{size}' in r
                    tag='formula'
                if v:
                    assert tag=='source' and int(v[2])==int(v[3])==size
                    tag=v[1];new=int(v[4]);old=int(v[5])
                    assert old==sum(tasks[i][3])+size and new*4<=old*3
                kinds[tag]+=1
                rows.append((mode,names[i],size,tag,r.count('  refute '),r.count('  reject split '),old,new))
            proof[mode+'_routes']=dict(kinds)
    with (dest/'scores.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('mode task inputs route formula_refutations split_refutations sequential_probes certified_probes'.split())
        w.writerows(rows)
    (dest/'answers.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(group,proof['readings'],proof['basic_routes'],proof['auto_routes'],flush=True)

if __name__=='__main__':
    folder=Path(sys.argv[1]);folder.mkdir()
    for name in sys.argv[2:]:check(folder,name)
