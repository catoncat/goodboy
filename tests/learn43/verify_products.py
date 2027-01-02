"""Build every distinct successful Goodboy program, verify actual stdout on the entire grid."""
from native import *
def products(d,out):
    out.mkdir();lib=oracle(d)
    coords=''.join(f'{i//57-28}\n{i%57-28}\n' for i in range(3249))
    built={};todo=0
    with (out/'verified.csv').open('w') as f:
        print('bank,id,mode,term,program,sha256,executable_bytes',file=f)
        for version in (4,3,2,1):
            rows=exam(lib,d/f'bank{version}.csv')
            cases={i:(query,truth)for _,i,query,truth in rows}
            detail=list(csv.DictReader((d/f'native/{version}/detail.csv').open()))
            for r in detail:
                mode=r['snapshot']
                if mode not in ('empty','rank-100','merge-100','active','random') or r['status']!='pass':continue
                i=int(r['id']);term=r['expression']
                lines,g=cases[i]
                if term not in built:
                    db=d/'native/memory'/(mode+'.db') if mode!='empty' else '-'
                    program=out/f'program-{version}-{i}-{mode}.boy'
                    t,_=call('infer',db,program,stdin=lines)
                    assert t.split()[0]==term
                    exe=out/'program'
                    sp.run([GB,'build',exe,program],env=ENV,check=True)
                    answer=sp.check_output([exe],env=ENV,input=coords,text=True)
                    assert list(map(int,answer.splitlines()))==list(g)
                    built[term]=program,signature(program),exe.stat().st_size,bytes(g)
                    if len(built)%50==0:print('compiled',len(built),flush=True)
                file,dig,size,ref=built[term]
                assert ref==bytes(g)
                print(version,i,mode,term,file.name,dig,size,sep=',',file=f);todo+=1
    print(len(built),'distinct programs,',todo,'passing observations, 3249 output lines checked for each distinct executable')
if __name__=='__main__':
    d=Path(sys.argv[1]).resolve();products(d,d/'products')
