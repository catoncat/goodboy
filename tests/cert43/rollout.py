"""Read a policy's questions and check the exact point where it stops."""
from challenge import *
def runearly(exe,ts,method):
    results=[];b=childtime();start=time.monotonic()
    with sp.Popen([exe],stdin=sp.PIPE,stdout=sp.PIPE) as p:
        for t in ts:
            p.stdin.write(method.encode()+b'\n');p.stdin.flush()
            obs=[]
            while True:
                v=p.stdout.readline().strip()
                if v.startswith(b'= '):break
                x=int(v)
                assert 0<=x<256 and x not in dict(obs) and len(obs)<24
                obs.append((x,t[x]))
                p.stdin.write(bytes([48+t[x],10]));p.stdin.flush()
            results.append((obs,v[2:]))
        p.stdin.close();assert p.wait()==0
    return results,round((childtime()-b)*1e3,3),round((time.monotonic()-start)*1e3,3)
def measure(d,exe,groups,methods):
    d.mkdir()
    with (d/'scores.csv').open('w') as f,(d/'cost.csv').open('w') as h,gzip.GzipFile(filename=str(d/'traces.csv.gz'),mode='wb',mtime=0) as data,io.TextIOWrapper(data) as out:
        w=csv.writer(f,lineterminator='\n');w.writerow('family method cases unique wrong queries'.split())
        b=csv.writer(h,lineterminator='\n');b.writerow('family method cpu_ms wall_ms'.split())
        z=csv.writer(out,lineterminator='\n');z.writerow('family method index status probes'.split())
        for k,ts in groups.items():
            for method in methods:
                raw,cpu,wall=runearly(exe,ts,method)
                b.writerow([k,method,cpu,wall])
                counts=Counter()
                for i,(t,(obs,r)) in enumerate(zip(ts,raw)):
                    status=validate(obs,t,r)
                    assert status in ('unique','ambiguous')
                    if status=='unique':assert witness(obs[:-1])[1] is not None
                    else:assert len(obs)==24
                    z.writerow([k,method,i,status,bytes(x for x,y in obs).hex()])
                    counts[status]+=1
                row=[k,method,len(ts),counts['unique'],counts['violated'],sum(len(obs) for obs,r in raw)]
                w.writerow(row);f.flush();print(*row,cpu,flush=True)
def develop(d,exe):
    a=[t for _,t in truthset()]
    b=[t for m,j,z,t in instruments()]
    c=[bytes(int(x&m==m) for x in range(256)) for m in range(1,256) if m.bit_count()<=4]
    measure(d,exe,{'original':a,'stress':c,'visible':b},'789')
if __name__=='__main__':develop(Path(sys.argv[1]),Path(sys.argv[2]).resolve())
