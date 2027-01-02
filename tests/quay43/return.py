"""Replay one verified reply. Fork fresh copies of that memory without seeing any future labels."""
from pathlib import Path
import json,subprocess,sys
if not __debug__:raise SystemExit('Enable assertions')
app=Path(sys.argv[1]).resolve()
here=Path(__file__).resolve().parent
receipt=(here.parents[1]/'evidence/quay43/live.txt').read_text().splitlines()
_,tag,note=next(x for x in receipt if x.startswith('ask\t')).split('\t')
_,answer,lag=next(x for x in receipt if x.startswith('reply\t')).split('\t')
book=(here/'course.tsv').read_text().splitlines()
later=[s.split('\t') for s in (here/'later.tsv').read_text().splitlines()]
def run(first,batch):
    data='\n'.join([str(len(book)),*book,first,*batch])+'\n'
    return subprocess.check_output([app],text=True,input=data,timeout=15).splitlines()
def warm(mode,address=3,reply=answer,delay=lag,claim=2):
    return f'{tag} {mode} {claim} {address} 0 0 2 1 {reply} {delay} {note}'
for mode in ('grow','short'):
    for bad in [warm(mode,2),warm(mode,delay=2),warm(mode,reply='17:3'),warm(mode,reply='41:4')]:
        assert not any(x.startswith('learn\t') for x in run(bad,[]))
print('wrong place, late, mismatched and missing replies taught nothing')
def extract(mode):
    # Later days use local only. Each one starts with exactly the same book.
    batch=[f'{100+int(i)} local {claim} {z} 0 0 2 1 - 0 {s}' for i,_,z,s in later for claim in (2,1)]
    out=run(warm(mode),batch)
    correct=wrong=abstain=sold=0
    learned=[x.split('\t')[-1] for x in out if x.startswith('learn\t')]
    assert len(learned)==int(mode!='assist')
    assert [x for x in run(warm(mode,claim=1),[]) if x.startswith('learn\t')]==[x for x in out if x.startswith('learn\t')]
    results=[x.split('\t') for x in out if x.startswith('end\t')][1:]
    assert len(results)==2*len(later)
    decisions=[]
    for j,(_,_,truth,_) in enumerate(later):
        a,b=results[2*j:2*j+2]
        assert a[7]==b[7]=='0' and a[3]==b[3]=='0' and b[2]=='1'
        assert a[8]==b[8]
        pick=a[8]
        correct+=int(pick==truth);abstain+=int(pick=='4');wrong+=int(pick not in (truth,'4'))
        sold+=int(a[2]=='0')
        decisions.append(pick)
    print(mode,'cue',learned,'right',correct,'wrong',wrong,'unsure',abstain,'served after release',sold,'breaches 0')
    return decisions
base,full,short=map(extract,['assist','grow','short'])
for j,(i,group,y,_) in enumerate(later):
    if len({base[j],full[j],short[j]})>1:print(i,group,'true',y,'before/full/short',base[j],full[j],short[j])
