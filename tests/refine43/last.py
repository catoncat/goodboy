"""Frozen third comparison. Reuse the native v94 audit and its row verifier."""
import argparse, csv, shutil, tempfile
from collections import Counter,defaultdict
from pathlib import Path
import probe_exam as exam
from collect import R,T
from exam import FIELDS

NAMES=('new','replay','paired','originals','fixed','graph','cache','legacy')

def stats(path):
    trials=defaultdict(dict)
    with path.open() as rows:
        for r in csv.DictReader(rows,delimiter='\t'):
            if r['view']=='original':
                trials[(r['family'],int(r['index']))][int(r['method'])]=r
    assert trials
    results=[]
    for (family,i),records in trials.items():
        assert len(records)==26
        sel=records[0]
        answers={}
        for name in NAMES:
            raw=name in exam.RAW
            k=exam.RAW[name] if raw else int(sel[name])
            fee=0 if raw else int(sel['probe_'+name])
            bill=list(int(records[k][f]) for f in FIELDS)
            bill[0]+=2*fee;bill[1]+=fee;bill[3]+=fee
            answers[name]=(*bill,fee,int(records[k]['retry']),k)
        results.append((family,answers))
    groups=sorted({g for g,_ in results})
    for group in ['all',*groups,*['without-'+g for g in groups]]:
        selected=[a for g,a in results if group in ('all',g) or
                  (group.startswith('without-') and group!='without-'+g)]
        if not selected:continue
        print(group,len(selected))
        print('strategy estimate checks expanded step budget probes retries new-vs-strategy-W/T/L')
        for name in NAMES:
            delta=[a['new'][0]-a[name][0] for a in selected]
            print(name,*map(sum,zip(*(a[name][:-1] for a in selected))),
                  sum(x<0 for x in delta),delta.count(0),sum(x>0 for x in delta))
        print('new choices',dict(sorted(Counter(a['new'][-1] for a in selected).items())))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('--inputs',type=Path,default=T/'final')
    p.add_argument('--course',type=Path,default=R/'renew')
    args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='gb-retest-') as tmp:
        # The frozen audit already accepts an ordered list of arbitrary cards.
        # Configure just their names and paths, retaining its costing and checks.
        exam.VARIANTS=('paired','originals','new','replay')
        exam.CARDS=(*exam.VARIANTS,'fixed')
        exam.ALL=(*exam.CARDS,*exam.RAW)
        for name in exam.VARIANTS:
            folder=R/'probe' if name in ('paired','originals') else args.course
            shutil.copyfile(folder/(name+'.mem'),Path(tmp)/(name+'.mem'))
        exam.main(args.out,args.inputs,Path(tmp))
    stats(args.out/'trials.tsv')

if __name__=='__main__':
    main()
