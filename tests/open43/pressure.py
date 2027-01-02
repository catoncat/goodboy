"""Apply a new question and revision mechanism without editing prior frozen solvers."""
from pathlib import Path
T=Path(__file__).resolve().parent
def generate():
    src=(T/'edit.boy').read_text()
    s=src[:src.index('fn main()')]+(T/'risk.boy').read_text()+src[src.index('fn main()'):]
    s=s.replace('let xs = new u32[256u];','let state = sketch();\n        let xs = new u32[256u];')
    i=s.index('            var x = choose(');j=s.index('            print(show(x));',i)
    s=s[:i]+'''            var x=choose(ys,xs,f,count,t,false);
            if t>=16u { x=pick(state,ys,x,f,g,useG,t,mode); }
'''+s[j:]
    s=s.replace('xs[t] = x; ys[x] = y;','xs[t] = x; ys[x] = y;\n            observe(state,x,y);')
    i=s.index('                if mode=="words"');j=s.index('                var v=f;',i)
    s=s[:i]+'''                let small=simplest(state);
                let certain=state.left[small]==0u;
                if certain {
                    each u in 256u { f[u]=state.seen[(small<<8u)+(u&small)]-1u; }
                    useG=false;
                }
'''+s[j:]
    s=s.replace('var free=missing;','var free=missing;\n                if certain { free=0u; }')
    s=s.replace('if stable>=12u && free==0u { use="1"; }','''if stable>=12u && free==0u && (certain || stable>=24u) { use="1"; }''')
    s=s.replace('if useG { note=edit; }','''if useG { note=edit; }
                    if certain { note="project="+show(small); }
                    note=note+" min="+show(state.size[small])+" gap="+show(gaps(state));''')
    return s
if __name__=='__main__':print(generate(),end='')
