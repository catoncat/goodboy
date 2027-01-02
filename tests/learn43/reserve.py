from banks import *
def load(src,label):
    spec=importlib.util.spec_from_file_location('reserve'+label,src)
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod
    spec.loader.exec_module(mod)
    return mod
def remaining(d,version):
    lib=oracle(d)
    seen={bytes(g) for _,_,_,g in original(lib,d/'arena')}
    for prior in range(1,version):
        for _,_,_,g in exam(lib,d/f'bank{prior}.csv'):seen.add(bytes(g))
    lines=(d/'arena/dev.txt').read_text().splitlines()
    dev=[]
    for k in range(0,len(lines),128):
        rows=[tuple(map(int,s.split())) for s in lines[k:k+128]]
        dev.append([((x+28)*57+y+28,z) for x,y,z in rows if max(abs(x),abs(y))<=28])
    dest=d/f'bank{version}.csv'
    with dest.open('x') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(('group','id','category','expression','sample_seed','sha256'))
        n=0
        plan=[('G',0,12),('H',92823397,80)] if version==3 else [('I',13799173,120)]
        for kind,seed,limit in plan:
            mod=load(E/'authors'/kind/'bank.py',kind)
            count=0
            for split in [1,2]:
                for category,s in mod.problems(split,seed+int(kind=='I')*split):
                    g=grid(lib,s)
                    if bytes(g) in seen or max(g)==min(g) or len(s)>75 or max(g)>=10**9 or min(g)<=-10**9:continue
                    if any(all(g[i]==z for i,z in rows) for rows in dev):continue
                    seen.add(bytes(g));n+=1;count+=1
                    w.writerow((kind,n+100,category,s,9401187+32957*version+n,hashlib.sha256(bytes(g)).hexdigest()))
                    if count==limit:break
                if count==limit:break
            print(kind,count)
    print(hashlib.sha256(dest.read_bytes()).hexdigest(),dest.name)
if __name__=='__main__':remaining(Path(sys.argv[1]).resolve(),int(sys.argv[2]))
