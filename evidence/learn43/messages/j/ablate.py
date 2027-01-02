from pathlib import Path
from bench import run
import resource,subprocess,time
s=Path('receive.c').read_text()
assert s.count('for(int a=0;a<np;a++)')==1
Path('work/no-compose.c').write_text(s.replace('for(int a=0;a<np;a++)','for(int a=0;a<0;a++)'))
subprocess.run(['cc','-std=c11','-O3','-I.','work/no-compose.c','-lm','-o','work/no-compose'],check=True)
def check(name,q):
    start=time.monotonic()
    with open('work/'+name+'.trace','w') as log:
        out=subprocess.run(['./rx','bytes.bin'],input=q,stdout=subprocess.PIPE,stderr=log,text=True,check=True).stdout
    print(name,len(out.splitlines()),time.monotonic()-start,resource.getrusage(resource.RUSAGE_CHILDREN))
check('cold','')
q=''.join(''.join(row for i,row in enumerate(Path(f+'.txt').read_text().splitlines(True)) if i%128<12) for f in ['course','dev','new'])
check('meas',q)
src=Path('bench.py').read_text().replace("['./rx',name+'.bin']","['./work/no-compose',name+'.bin']")
exec(src.split("if __name__")[0])
run(['bytes'],['course','dev','new'],'work/single-')
