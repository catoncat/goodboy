"""Drop observations while preserving the first three charts' actual induced rewrites."""
from measure import *
def build(d):
    s=d/'signal'
    sp.run(['cc','-std=c11','-O3','-I',s,T/'cost.c','-lm','-o',s/'cost'],check=True)
    return s
def shrink(d):
    s=build(d);out=d/'shrink';out.mkdir()
    source=(E/'messages/k/bytes.bin').read_bytes()
    words=[source[i:i+3] for i in range(0,3*96,3)]
    panels=[words[i:i+32] for i in range(0,len(words),32)]
    def encode(groups):return b''.join(bytes([len(t)])+b''.join(t) for t in groups)
    def read(groups):
        (s/'small.bin').write_bytes(encode(groups))
        t=sp.run(['./cost','compact','16000','small.bin'],cwd=s,capture_output=True,text=True,input='',check=True)
        return [r for r in t.stderr.splitlines() if r.startswith('plan ')]
    target=read(panels)
    assert len(target)==4
    (out/'plans.txt').write_text('\n'.join(target)+'\n')
    with (out/'removals.csv').open('w') as f:
        print('chart,observation,prior_count,dropped',file=f)
        for i in range(len(panels)):
            for j in reversed(range(32)):
                if len(panels[i])==1:break
                trial=panels.copy();trial[i]=panels[i][:j]+panels[i][j+1:]
                ok=read(trial)==target
                print(i+1,j+1,len(panels[i]),int(ok),sep=',',file=f)
                if ok:panels=trial
    assert read(panels)==target
    (out/'small.bin').write_bytes(encode(panels))
    print('sizes',list(map(len,panels)),len(encode(panels)),target)
if __name__=='__main__':shrink(Path(sys.argv[1]).resolve())
