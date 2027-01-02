"""Post-freeze differential check of the small-denominator recovery pass."""
import random, subprocess, pathlib, tempfile
P=pathlib.Path
rand=random.Random(387594)
tool=P('build/goodboy-cc')
count=total=compiled=0
with tempfile.TemporaryDirectory() as tmp:
    work=P(tmp)
    for r in (3,4,7,11,16,28,32):
        grid=subprocess.check_output([tool,'--input-grid',str(r)])
        pts=list(map(int,grid.split()))
        xy=list(zip(pts[::2],pts[1::2]))
        assert len(set(xy))==len(xy)==(2*r+1)**2
        for j in range(20):
            a,b,c=(rand.randint(-900,900) for _ in range(3))
            d=rand.randint(1,32)
            raw=''.join(f'{(x*a+y*b+c)//d}\n' for x,y in xy).encode()
            p=subprocess.run([tool,'--band-grid',str(r)],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
            a1,b1,c1,d1=map(int,p.stderr.split(b',')[0].split()[1:])
            assert 0<d1<=d
            assert all((x*a+y*b+c)//d==(x*a1+y*b1+c1)//d1 for x,y in xy)
            count+=1;total+=len(xy)
            if j==0:
                source=work/'x.boy';source.write_bytes(p.stdout)
                exe=work/'x'
                subprocess.run(['build/goodboy','build',exe,source],check=True)
                assert subprocess.check_output([exe],input=grid)==raw
                compiled+=1
        for fn in (lambda x,y:x*x+y,lambda x,y:abs(x-y),lambda x,y:int(x==1 and y==0)):
            raw=''.join(f'{fn(x,y)}\n' for x,y in xy).encode()
            p=subprocess.run([tool,'--band-grid',str(r)],input=raw,stdout=subprocess.PIPE)
            assert p.returncode==2 and not p.stdout
print(f'{count} grids, {total} points matched. {compiled} compiled grids matched. 21 nonlinear controls refused.')
