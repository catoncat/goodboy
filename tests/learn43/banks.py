"""Build the two evaluation sets outside all search processes."""
import ctypes as C, hashlib, subprocess as sp, importlib.util, csv, sys
from pathlib import Path
T=Path(__file__).resolve().parent
R=T.parents[1]
E=R/'evidence/learn43'
Grid=C.c_int64*3249
Indices=C.c_int*12

def oracle(where):
    name=where/'judge.so'
    sp.run(['cc','-std=c11','-O3','-fPIC','-shared',T/'oracle.c','-o',name],check=True)
    lib=C.CDLL(str(name))
    lib.truth_grid.argtypes=[C.c_char_p,C.c_int,C.POINTER(C.c_int64)]
    lib.witness.argtypes=[C.c_char_p,C.POINTER(C.c_int64),C.POINTER(C.c_int64)]
    lib.sample.argtypes=[C.c_uint64,C.POINTER(C.c_int)]
    return lib

def check(lib,expr,truth):
    if expr=='?':return 'none',''
    bad=C.c_int64()
    p=lib.witness(expr.encode(),truth,C.byref(bad))
    if p<0:return 'invalid',''
    if p==0:return 'pass',''
    i=p-1
    return 'wrong',f'{i//57-28} {i%57-28} {bad.value} {truth[i]}'

def grid(lib,expr='',id=0):
    g=Grid()
    if lib.truth_grid(expr.encode(),id,g)!=0:raise ValueError('invalid expression')
    return g

def samples(lib,g,seed):
    ind=Indices()
    assert lib.sample(seed,ind)==12 and len(set(ind))==12
    return ''.join(f'{i//57-28} {i%57-28} {g[i]}\n' for i in ind)

def original(lib,lab):
    lines=(lab/'course.txt').read_text().splitlines(True)
    return [('course',i,''.join(lines[128*(i-1):128*(i-1)+12]),grid(lib,id=i)) for i in range(1,101)]

def prepare(root,split,library=E/'authors'):
    lab=root/'arena'
    lib=oracle(root)
    seen={bytes(g) for _,_,_,g in original(lib,lab)}
    lines=(lab/'dev.txt').read_text().splitlines()
    dev=[]
    for k in range(0,len(lines),128):
        rows=[tuple(map(int,s.split())) for s in lines[k:k+128]]
        dev.append([((x+28)*57+y+28,z) for x,y,z in rows if max(abs(x),abs(y))<=28])
    if split==2:
        for r in csv.DictReader((root/'bank1.csv').open()):
            seen.add(bytes(grid(lib,r['expression'])))
    dest=root/f'bank{split}.csv'
    with dest.open('x') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(('group','id','category','expression','sample_seed','sha256'))
        n=0
        for kind,seed,limit in [('G',24398711,24),('H',78176039,96)]:
            src=library/kind/'bank.py'
            spec=importlib.util.spec_from_file_location('bank'+kind,src)
            module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module
            spec.loader.exec_module(module)
            bank=module.problems(split,seed+(split-1)*530931)
            count=skips=0
            for name,expr in bank:
                g=grid(lib,expr)
                if len(expr)>75 or max(g)>=10**9 or min(g)<=-10**9:
                    skips+=1;continue
                if bytes(g) in seen or max(g)==min(g) or any(all(g[i]==z for i,z in rows) for rows in dev):
                    skips+=1;continue
                seen.add(bytes(g));n+=1;count+=1
                w.writerow((kind,n+100,name,expr,(708181 if split==1 else 490531)+n,hashlib.sha256(bytes(g)).hexdigest()))
                if count==limit:break
            print(split,kind,count,'skipped',skips)
    print(hashlib.sha256(dest.read_bytes()).hexdigest(),dest.name)

def exam(lib,src,offset=0):
    out=[]
    for r in csv.DictReader(src.open()):
        g=grid(lib,r['expression'])
        assert hashlib.sha256(bytes(g)).hexdigest()==r['sha256']
        out.append((r['group'],int(r['id']),samples(lib,g,int(r['sample_seed'])+offset),g))
    return out
if __name__=='__main__':
    prepare(Path(sys.argv[1]).resolve(),int(sys.argv[2]))
