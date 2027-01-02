"""Fixed-arm intervention. Rerun frozen rules, then use the original arm on unaltered other."""
import argparse
from collections import defaultdict, namedtuple
import csv
from pathlib import Path
import subprocess
import sys

if not __debug__: raise SystemExit("run with assertions enabled")
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('root',type=Path)
ap.add_argument('model',type=Path)
ap.add_argument('out',type=Path)
ap.add_argument('--group',action='append',type=Path,help='Only run custom folders with cases.txt and pairs.txt. Optional answers.txt.')
args=ap.parse_args()
root=args.root.resolve()
exe=args.model.resolve()
out=args.out.resolve()
out.mkdir(parents=True,exist_ok=True)
evidence=root/'evidence/invariant43'
tests=root/'tests/invariant43'
sys.path.insert(0,str(root/'tests/experience43'))
from judge import replay,reference

def read(path): return path.read_text().splitlines()

def send(program,lines):
    data=subprocess.check_output([*program],input='\n'.join(lines)+'\n',text=True,timeout=120)
    result=data.splitlines()
    assert len(result)==len(lines)
    return result

def dump(name,rows):
    with (out/name).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

gates={}
for line in read(evidence/'memory.txt'):
    if line.startswith('gate '):
        i,e,t,a,b,flips,total=map(int,line.split()[1:])
        gates['g'+str(i)]=(e,t,a,b)
assert set(gates)==set('g'+str(i) for i in range(5))
panels={'primary':['held1','held2'],'further':['freshA','freshB']}
def family(g,i):
    if g=='held1': return 'coating' if i<=20 else 'brightness'
    if g=='held2': return 'gauge' if i<=18 else 'routing'
    return {'freshA':'camera','freshB':'film'}[g]

T=namedtuple('Trial','chosen actual reads expansions rounds trace')
def trial(parts):
    r,word,cost,ex,rounds,tr=parts
    return T(int(r),word,int(cost),int(ex),int(rounds),tr)
archive={}
proof={}
items=[]
def panel_rows(panel,groups,custom=False):
    if not custom:
        with (evidence/panel/'trials.csv').open() as f:
            for row in csv.DictReader(f):
                if row['variant'] not in ['original','other'] or row['policy'] not in gates:continue
                key=(row['group'],int(row['id']),row['variant'],int(row['cap']),row['policy'])
                assert key not in archive
                archive[key]=trial([row[k] for k in T._fields])
        with (evidence/panel/'proofs.csv').open() as f:
            for row in csv.DictReader(f):
                if row['variant']=='other':
                    proof[row['group'],int(row['id'])]=row['status']
    for folder in groups:
        group=folder.name
        src=read(folder/'cases.txt')
        if not custom and panel=='primary':
            other=send([sys.executable,'-B',tests/'perturb/make.py'],src)
        else:
            other=read(folder/'pairs.txt')
        assert src and len(src)==len(other)
        want=read(folder/'answers.txt') if (folder/'answers.txt').is_file() else [None]*len(src)
        assert len(want)==len(src)
        for i,(x,y,w) in enumerate(zip(src,other,want),1):
            if custom:
                left=reference(x)
                right=reference(y)
                if '?' in (left,right): raise RuntimeError(f'{group} {i}: independent judge limit')
                assert left==right and w in (None,left),(group,i,left,right,w)
                w=left
            assert w is not None and w!='?'
            assert w=='-' or (replay(x,w) and replay(y,w))
            items.append((panel,group,group if custom else family(group,i),i,x,y,w,
                          'shortlex' if custom else proof[group,i]))
if args.group:
    assert len(set(f.name for f in args.group))==len(args.group) and all(f.name not in ('','ALL') for f in args.group)
    panel_rows('custom',args.group,True)
else:
    for panel,groups in panels.items(): panel_rows(panel,[tests/g for g in groups])
all_input=[row[4] for row in items]+[row[5] for row in items]
n=len(items)
records=[]
for cap in (50000,2000000):
    for gate,policy in gates.items():
        results=[trial(s.split()) for s in send([exe,*map(str,policy),str(cap)],all_input)]
        original,routed=results[:n],results[n:]
        fixed=[None]*n
        for arm in sorted(set(r.chosen for r in original)):
            assert arm in policy[2:]
            ix=[j for j,r in enumerate(original) if r.chosen==arm]
            # The exact same other input, including every original column and row.
            vals=send([exe,str(arm),str(cap)],[items[j][5] for j in ix])
            for j,s in zip(ix,vals): fixed[j]=trial([arm,*s.split()])
        for (panel,group,typ,i,x,y,w,cert),a,b,c in zip(items,original,fixed,routed):
            assert c.chosen in policy[2:]
            assert b.chosen==a.chosen
            assert b.chosen!=c.chosen or b==c,(group,i,gate,b,c)
            if not args.group:
                for variant,k in [('original',a),('other',c)]:
                    assert archive[group,i,variant,cap,gate]==k,(group,i,variant,cap,gate,k)
            row=dict(panel=panel,group=group,family=typ,id=i,cap=cap,gate=gate,expected=w,
                     proof=cert,switched=int(a.chosen!=c.chosen))
            for phase,t in zip(('original','fixed','native'),(a,b,c)):
                assert t.actual in (w,'?') and 0<=t.reads<=cap,(group,i,gate,phase,t,w)
                row[phase+'_ok']=int(t.actual==w)
                row.update({phase+'_'+k:v for k,v in t._asdict().items()})
            for phase,u,v in [('edit',a,b),('switch',b,c)]:
                row[phase+'_saved']=int(u.actual=='?' and v.actual!='?')
                row[phase+'_lost']=int(u.actual!='?' and v.actual=='?')
                row[phase+'_reads']=v.reads-u.reads
                row[phase+'_expansions']=v.expansions-u.expansions
            assert row['edit_reads']+row['switch_reads']==c.reads-a.reads
            records.append(row)
if not args.group: assert len(archive)==len(records)*2
dump('records.csv',records)
subsets=defaultdict(list)
for r in records:
    for label in ('ALL',r['family']):
        subsets[r['panel'],label,r['cap'],r['gate']].append(r)
summary=[]
for (panel,label,cap,gate),rs in sorted(subsets.items()):
    row=dict(panel=panel,family=label,cap=cap,gate=gate,n=len(rs))
    for field in ('switched','original_ok','fixed_ok','native_ok','edit_saved','edit_lost','switch_saved','switch_lost',
                  'original_reads','fixed_reads','native_reads','edit_reads','switch_reads',
                  'original_expansions','fixed_expansions','native_expansions','edit_expansions','switch_expansions'):
        row[field]=sum(r[field] for r in rs)
    row['both_other_ok']=sum(r['fixed_ok'] and r['native_ok'] for r in rs)
    row['switch_reads_both_ok']=sum(r['switch_reads'] for r in rs if r['fixed_ok'] and r['native_ok'])
    row['cheaper_switch']=sum(r['switch_reads']<0 and r['fixed_ok'] and r['native_ok'] for r in rs)
    row['dearer_switch']=sum(r['switch_reads']>0 and r['fixed_ok'] and r['native_ok'] for r in rs)
    assert row['native_ok']-row['fixed_ok']==row['switch_saved']-row['switch_lost']
    summary.append(row)
dump('summary.csv',summary)
print(n,'paired tasks,',len(records),'triples,',len(archive),'archived trials matched')
for r in summary:
    if r['family']=='ALL':
        print(r['panel'],r['cap'],r['gate'],r['switched'],'switches',
              r['original_ok'],r['fixed_ok'],r['native_ok'],'correct, switch +',r['switch_saved'],'-',r['switch_lost'],
              'read deltas',r['edit_reads'],r['switch_reads'])
