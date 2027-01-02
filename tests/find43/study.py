"""Run independent synthesis policies inside the real compiler. No candidate code in Python."""
from pathlib import Path
import sys, subprocess as sp, tempfile, re, os, csv, time, statistics, itertools, importlib.util, gzip
T=Path(__file__).resolve().parent
R=T.parents[1]; INPUT=T/'independent'; E=R/'evidence/find43'
GB=R/'build/goodboy'; LAB=R/'build/find-lab'
def dev():
    out=[]
    for k in ('langtest','verify','intent','scale'):
        for path in sorted((INPUT/k).glob('*.boy')):
            s=path.read_text()
            s=s[s.index('discover fn'):]
            s=re.split(r'\n(?:fn |// |discover fn )',s,maxsplit=1)[0].strip()
            s=re.sub(r'discover fn \w+', 'discover fn '+k+'_'+path.stem, s)
            out.append((k+'_'+path.stem,s))
    forms=[
    'x*47u+y*18u+19u','x*y+x+y+1u','(x+3u)*(x+3u)+y*9u','(x + y + 2u)/3u',
    '(x*7u+y*11u)/6u','(x % 7u)*30u+(y % 3u)','(x ^ y)*13u+42u','(x&7u) * (y&3u)',
    'if x+y<24u {return x+2u*y;} return 80u;', 'if x < y {return y-x;} return x-y;',
    'if x == 19u && y == 12u {return 7u;} return 0u;',
    'if x >= 11u {return 34u+2u*x+7u*y;} return 3u*x+7u*y;',
    'if x+2u*y>40u {return 39u;} return 14u;', 'if x*y>100u {return x*y-100u;} return 0u;',
    'if (x+y)%2u == 0u {return 100u;} return 0u;','if x < 5u {return y;} if x < 10u {return y+10u;} return y+100u;',
    'if (x&y)==0u {return 14u;} return (y^x)+13u;','return (x*x*x+7u*y*y) % 11u;',
    'if y == 0u {return 0u;} return x/y;', 'if x*y==0u {return 0u;} return (x*y+31u)/32u;']
    for i,body in enumerate(forms):
        if not body.endswith(';'):body='return '+body+';'
        out.append(('trial'+str(i),'discover fn trial%d(x:u32,y:u32) -> u32 over (43u,29u) { %s }'%(i,body)))
    return out
def command(argv,**kwargs):
    p=sp.run(argv,stdout=sp.PIPE,stderr=sp.PIPE,timeout=90,**kwargs)
    if p.returncode:raise RuntimeError(str(argv)+' exit '+str(p.returncode)+'\n'+p.stderr.decode()[-1500:])
    return p
def parse(text,names):
    logs=text.split('discover ')[1:]
    assert len(names)==len(logs),(len(logs),len(names),text[:400])
    for label,r in zip(names,logs):
        n=int(re.search('domain=(\\d+)',r)[1])
        v=re.search(r'verified (\d+)/(\d+), nodes=(\d+), samples=(\d+), revisions=(\d+)',r)
        rounds=r.count('  refute ')
        if v:
            size,total,cost,rows,changes=map(int,v.groups())
            assert size==total==n and changes==rounds
        else:cost=rows=0
        yield [label,n,int(bool(v)),rounds,cost,rows,int('  install ' in r)]
def policies(folder,programs,policies,lab=LAB):
    folder.mkdir()
    labels=[k for k,s in programs]
    code='\n'.join(s for k,s in programs)+'\nfn main() {}\n'
    (folder/'sources.boy').write_text(code)
    with (folder/'scores.csv').open('w') as g,(folder/'cost.csv').open('w') as h:
        w=csv.writer(g,lineterminator='\n');c=csv.writer(h,lineterminator='\n')
        w.writerow('policy task size verified counterexamples nodes proposal_rows adopted'.split())
        c.writerow(['policy','wall_ms'])
        for name in policies:
            cmd=[lab,'--check','--explain']
            if name.endswith('-once'):cmd.append('--discovery=once')
            if name.endswith('-passive'):cmd.append('--discovery=passive')
            start=time.monotonic()
            r=command([*cmd,folder/'sources.boy'],env=dict(os.environ,GD_POLICIES=name.split('-')[0]))
            dt=(time.monotonic()-start)*1000
            text=r.stderr.decode()
            (folder/(name+'.log.gz')).write_bytes(gzip.compress(r.stderr,mtime=0))
            rows=list(parse(text,labels))
            for row in rows:w.writerow([name,*row])
            c.writerow([name,round(dt,3)])
            wins=[a for a in rows if a[2]]
            print(name,len(wins),'adopted',sum(a[6] for a in rows),'revised',sum(a[3]>0 for a in wins),'nodes',sum(a[4] for a in wins),'ms',round(dt,2),flush=True)
if __name__=='__main__':
    policies(Path(sys.argv[1]),dev(),sys.argv[2:],Path(os.environ.get('LAB',LAB)))
