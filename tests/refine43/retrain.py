"""Train parent, grouped and ordinary augmentation controls from old tasks."""
from collect import R, F, G, ROOT, run
from pathlib import Path
import sys, tempfile, subprocess as sp
from collections import Counter

def blocks(path):
    for block in path.read_text().split('end\n')[:-1]:
        box,pair,*raw=block.splitlines()
        assert 1<=len(raw)<=3 and box.startswith('box ') and pair.startswith('pair ')
        yield box.split(),pair.split(),raw

def train(source,out):
    out.mkdir(exist_ok=True,parents=True)
    text=source.read_text()
    with tempfile.TemporaryDirectory(prefix='gb-rebuild-') as temp:
        exe=Path(temp)/'learn'
        run(G,'release',exe,ROOT/'tools/refine43/rebuild.boy')
        for name,options in [('rebuild',[]),('parent',['--originals'])]:
            trace=run(exe,*options,'--trace',stdin=text)
            card=run(exe,*options,stdin=text)
            assert card==trace.splitlines(keepends=True)[-1]
            (out/(name+'.mem')).write_text(card)
            (out/(name+'.trace')).write_text(trace)
            print(name,card.strip())
    assert (out/'parent.mem').read_bytes()==(F/'final/course.mem').read_bytes()
    rows=[]; originals=[]; counter=[]; empirical=[]; hidden=[]
    for box,pair,lines in blocks(source):
        originals.append(lines[0])
        rows.append(lines[0])
        empirical.append(lines[0])
        counter.append(lines[0])
        if box[1]!='65':
            rows.extend(lines[1:])
            if pair[-1]!=pair[-2]:
                empirical.append(lines[1])
                counter.append(lines[0])
        r=lines[0].split()
        r[2]='1'
        hidden.append(' '.join(r))
    assert len(originals)==553 and len(rows)==961
    assert '\n'.join(originals)+'\n'==(F/'final/course.txt').read_text()
    for name,data in [('augment',rows),('flips',empirical),('repeat',counter),('noaction',hidden)]:
        card=run(G,'remember',stdin='\n'.join(data)+'\n')
        (out/(name+'.mem')).write_text(card)
        print(name,len(data),card.strip())
    (out/'fixed.mem').write_bytes((F/'final/fixed.mem').read_bytes())
    for mem in out.glob('*.mem'):
        assert run(G,'emit','--read-experience',mem)==mem.read_text()

if __name__=='__main__':
    train(Path(sys.argv[1]),Path(sys.argv[2]))
