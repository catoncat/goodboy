"""Independent replay of emitted winners and a post-freeze diagnosis of search failures."""
from pathlib import Path
import json,sys,hashlib,tempfile,statistics,importlib,subprocess,random
from discover import ROOT, HERE, CC, dig, compute_oracle
from defer import find
E=ROOT/'evidence/v42'

def audit(work):
    frozen=json.loads((E/'third-freeze.json').read_text())
    for key,name in [('engine','discover'),('second','reinvent'),('third','defer')]:
        assert frozen[key]==dig(HERE/(name+'.py'))
    for group,n in [('',2),('second-',3),('third-',4)]:
        for i in range(1,n+1):
            name='mystery'+(str(i) if i>1 else '')
            rec=json.loads((E/(group+name+'.json')).read_text())
            src=E/(group+name+'.boy')
            assert rec['problem']==frozen[name]==dig(HERE/(name+'.py'))
            assert src.read_text()==rec['artifacts'][rec['choice']]['text']
            seed=rec['seed']
            pair,ref,_=importlib.import_module(name).task(seed)
            assert pair==rec['pair']
            app=work/'verify'
            subprocess.run([CC,'release',app,src],check=True,timeout=45)
            matrix=compute_oracle(ref)
            inp=[];out=[]
            for a in range(64):
                for b in range(64):
                    inp.append(bytes([48+a,48+b,10]))
                    out.append(str(matrix[a][b])+'\n')
            r=random.Random(982527+i)
            for length in [0,1,3,9,31,123,319,501]:
                s=[r.randrange(64) for _ in range(length)]
                inp.append(bytes(x+48 for x in s)+b'\n')
                out.append(str(sum(ref(a,b) for j,b in enumerate(s) for a in s[:j])%2**32)+'\n')
            # A repeated event exercises u32 wrap even in the deferred diagonal.
            amplitude=135791
            inp.append(b'5'*amplitude+b'\n')
            out.append(str(ref(5,5)*(amplitude*(amplitude-1)//2)%2**32)+'\n')
            got=subprocess.check_output([app],input=b''.join(inp),timeout=30)
            assert got==''.join(out).encode(),name
            print(src.name,rec['choice'],len(out),'requests OK')
    return matrix

def sensitivity(m):
    report={}
    for smart in [0,1]:
        found=[];width=[];spent=[]
        for seed in range(32):
            s=find(m,seed,smart)
            found.append(next((j+1 for j,v in enumerate(s['attempts']) if v[4]==0),None))
            width.append(s['best'][0]['width'])
            spent.append(s['cpu_s'])
        report['guided' if smart else 'random']=dict(first=found,width=width,cpu_s=spent)
        print('guided' if smart else 'random','no remaining edges',sum(i!=None for i in found),
              'of 32, median width',statistics.median(width),'median search ms',round(1e3*statistics.median(spent),2))
    # A direct falsification test: if the entire skew part is a single
    # potential difference, any reference symbol recovers it exactly.
    anchor=[]
    for a in range(64):
        p=[m[i][a]-m[a][i] for i in range(64)]
        anchor.append(sum(m[i][j]-p[i]!=m[j][i]-p[j] for i in range(64) for j in range(i)))
    report['anchor']=anchor
    print('after inspection, direct reference-column construction, no edges',anchor.count(0),'of 64 anchors')
    return report

if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='gb-independent-') as d:
        m=audit(Path(d))
    s=sensitivity(m)
    if len(sys.argv)>1: Path(sys.argv[1]).write_text(json.dumps(s,indent=1)+'\n')
