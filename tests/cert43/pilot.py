"""Development trials on the previous archive. The solver gets only a stream of digits."""
from rule import *
import sys, subprocess as sp, resource, time
def fixed():
    a=max((r for r in csv.DictReader((E/'culture43/geometry/scores.csv').open()) if r['arm']=='intervene'),key=lambda r:int(r['four']))
    msg=bytes.fromhex(a['program'])
    xs=[];x=0
    for i in range(24):xs.append(x);x^=msg[i%len(msg)]
    assert len(set(xs))==24
    return bytes(xs)
def interact(p,t,s):
    def send(v):
        p.stdin.write(v+b'\n');p.stdin.flush()
        ans=p.stdout.readline()
        if not ans:raise RuntimeError('instrument process exited')
        return ans.strip()
    obs=[]
    row=send(s.encode())
    for i in range(24):
        x=int(row)
        assert 0<=x<256 and x not in dict(obs)
        y=t[x];obs.append((x,y));row=send(bytes([48+y]))
    return obs,row
def validate(obs,t,rule):
    cert=check(t,obs)
    if rule==b'?':assert cert=='ambiguous'
    elif rule==b'!':assert cert=='outside'
    else:
        mask,data=rule.split();m=int(mask)
        assert 0<=m<256 and m.bit_count()==4 and len(data)==16
        values=dict(zip([x for x in range(256) if x&m==x],data))
        assert bytes(values[x&m]-48 for x in range(256))==witness(obs)[0]
        assert cert in ('unique','violated')
    return cert
def pilot(path,student):
    ts=archive()
    with sp.Popen([student],stdin=sp.PIPE,stdout=sp.PIPE) as p,path.open('w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow('method prefix pair table mux weight dense_violations unique'.split())
        for m in range(4):
            for b in (24,16,12,8,0):
                if b==24 and m:continue
                cfg=str(m)+fixed()[:b].hex()
                a={k:0 for k,t in ts}
                for k,t in ts:
                    obs,row=interact(p,t,cfg);c=validate(obs,t,row)
                    a[k]+=int(c in ('unique','violated'))
                w.writerow([m,b,a['pair'],a['table'],a['mux'],a['weight'],a['dense'],sum(a.values())-a['dense']]);f.flush()
        p.stdin.close();assert p.wait()==0
if __name__=='__main__':pilot(Path(sys.argv[1]),sys.argv[2])
