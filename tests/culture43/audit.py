"""Replay sparse handoffs, then withdraw a fragment or rotate the action/effect pairs."""
from behavior import *
def audit(d,student):
    used,kinds=exclude()
    exams={(c,i):cases(821553+c*10831+i,['table']*8,8,used) for c in range(6) for i in range(17)}
    tests=cases(5071826,kinds,144,used)
    assert (d/'held.txt').read_bytes()==b''.join(k.encode()+b' '+v+b'\n' for k,v in tests)
    with (d/'outcomes.csv').open() as f:
        scores={}
        for r in csv.DictReader(f):
            cid=int(r['chain']),r['mode'],int(r['generation'])
            j=int(r['task']);pred=interpret(r['prediction'].encode())
            assert r['family']==tests[j][0] and r['status']==('none' if pred is None else 'pass' if pred==tests[j][1] else 'wrong')
            assert len(scores.setdefault(cid,[]))==j
            scores[cid].append(r['status'])
    assert len(scores)==180 and all(len(v)==144 for v in scores.values())
    records={}
    for row in (d/'transmission.jsonl').read_text().splitlines():
        c,mode,i,seed,idx,t,piece=json.loads(row)
        assert len(t)==23 and piece==censor(t,mode,95170+4217*c+i)
        world=exams[c,i][0][1]
        for j,(x,b,u,a) in enumerate(t):
            assert world[x]==ord(b) and world[x^u]==ord(a)
            if j:assert t[j-1][0]^t[j-1][2]==x
        if mode=='partial':
            assert len(piece)==6 and all(t.index(s) in range(23) for s in piece)
            assert len({v for x,_,a,_ in piece for v in (x,x^a)})==12
        records[c,mode,i]=seed,idx,t,piece
    assert len(records)==612
    with (d/'causal.csv').open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow('chain intervention winner pass wrong gained lost'.split())
        for c in range(6):
            parent=records[c,'partial',15][-1]
            seed,old_idx,old_trace,_=records[c,'partial',16]
            swapped=[a[:2]+b[2:] for a,b in zip(parent,parent[1:]+parent[:1])]
            edits={'keep':parent,'swap':swapped,**{f'omit{j}':parent[:j]+parent[j+1:] for j in range(6)}}
            for label,example in edits.items():
                programs=newborn(example,seed)
                runs=show_once(student,programs,exams[c,16])
                idx=max(range(8),key=lambda j:runs[j][2])
                _,answers,(good,bad,_)=show_once(student,[programs[idx]],tests)[0]
                before=scores[c,'partial',16];after=[s for s,r in answers]
                if label=='keep':assert idx==old_idx and runs[idx][0]==old_trace and before==after
                def diff(a,b):return ' '.join(str(i) for i,(x,y) in enumerate(zip(a,b)) if x=='pass' and y!='pass')
                w.writerow((c,label,idx,good,-bad,diff(after,before),diff(before,after)))
    print('Verified 612 trajectories, 25920 final predictions, 48 handoff interventions')
if __name__=='__main__':audit(Path(sys.argv[1]),Path(sys.argv[2]).resolve())
