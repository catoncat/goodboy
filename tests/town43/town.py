"""Independent evaluator and event-boundary harness. All world transitions live in Goodboy."""
import itertools, tempfile, time, subprocess as sp, sys, re, json, hashlib, os
from pathlib import Path
from statistics import median
ROOT=Path(__file__).resolve().parents[2]
G=ROOT/'build/goodboy'; MAIN=ROOT/'examples/town.boy'; OLD=ROOT/'examples/town_old.boy'
E=ROOT/'evidence/town43'
KEYS=('a_body','a_min','b_min','b_body')
H='ac'+'.'*29+'b.?'
H2='ab'+'.'*29+'c.?'
def cost(task,b,d,p,r):
    if task=='a':
        weeks=(max(0,d-(12 if p else 5))+4)//5
        return min(b, (weeks+1)//2 if r else weeks)
    if task=='b':
        if d<=2 or (p and d<=10):return 0
        return min(b,next(i for i in range(11) if i*(i+1)>=b+d+2*r))
    return 0
def play(law,line):
    # Independent transaction ledger, compared after every visible event.
    tabs={};day=income=0;stock=3;ans=[]
    for op in line:
        if op=='.':day+=1
        elif op in 'abc':
            stock-=1;tabs[ord(op)-97]=(day,10)
        elif op=='?':ans.append('books '+' '.join(map(str,[day,stock,income,*[tabs.get(i,(0,0))[1] for i in range(3)]])))
        elif op=='!':
            for i in range(3):
                opened,b=tabs.get(i,(0,0))
                fee=cost(law,b,day-opened,int(i==2),int(i==1))
                payment=min(14,b+fee)
                income+=payment;tabs[i]=(opened,max(0,b+fee-14))
                ans.append(f'bill {i} {fee} {14-payment} {tabs[i][1]}')
            count,income=divmod(income,11);stock+=count*2
            ans.extend([f'oven {stock} {income}','petition 1 flood shelter'])
        else:
            give=int(op=='+' and stock>0);stock-=give;ans.append(f'shelter {give}')
    return '\n'.join(ans)+'\n'
def wrap(key,raw):
    mode=key.split('_')[1]
    allowed=set('b d p r n val z k i q x y t g f j u true false let if else each in return'.split())
    if len(raw)>800 or not re.fullmatch(r'[a-z0-9_ \t\r\n(){}+*/%<>=!&|^-]+' if mode=='min' else r'[a-z0-9_ \t\r\n(){}+*/%<>=!&|^;-]+',raw):
        raise ValueError('outside permitted vocabulary')
    if set(re.findall('[a-z_]+',raw))-allowed or '//' in raw or '/*' in raw:raise ValueError('unknown token')
    sig='fn charge(b:u32,d:u32,p:u32,r:u32) -> u32'
    if mode=='min':return f'discover {sig} over (11u,32u,2u,2u) {{ first n in 11u {{ {raw} }} }}\n'
    return f'{sig} {{ {raw} }}\n'
def run(argv,inp=''):
    p=sp.run(argv,input=inp,capture_output=True,text=True,timeout=8)
    if p.returncode:raise RuntimeError(p.stderr[-500:])
    return p.stdout,p.stderr
def enact(exe,line):
    return run([exe],line+'\n')[0]
def verify(key,exe):
    table=run([exe,'scan'])[0].splitlines()
    expected=[str(cost(key[0],*x)) for x in itertools.product(range(11),range(32),range(2),range(2))]
    assert table==expected,key
    changed=sum(x!='0' for x in expected)
    cases=0
    for history in [H,H2,'a.?.b....c?','?.?','cb..a............?','c'+'.'*31+'?']:
        for tail in ['','!?','!+?','!-?']:
            s=history+tail
            assert enact(exe,s)==play(key[0],s),(key,s)
            cases+=1
    return {'input_rows':len(expected),'changed_rows':changed,'journals':cases}
def accept(key,raw,tmp,start):
    start_file=time.time_ns()
    src=wrap(key,raw)
    source=tmp/'new.boy';source.write_text(src)
    exe=tmp/'app'
    begin=time.time_ns()
    _,trace=run([G,'release',exe,'--explain',MAIN,source])
    compiled=time.time_ns()
    out=enact(exe,H+'!?')
    live=time.time_ns()
    assert out==play(key[0],H+'!?') and out!=play('old',H+'!?')
    score=verify(key,exe)
    end=time.time_ns()
    return dict(key=key,start_ns=start,observed_ns=start_file,compile_start_ns=begin,compiled_ns=compiled,first_effect_ns=live,verified_ns=end,body=raw,source_bytes=len(src.encode()),trace=trace,out=out,**score)
def watch(folder):
    root=Path(folder); pending=set(KEYS)
    while pending:
        for key in tuple(pending):
            dest=root/key; a=dest/'response.txt'
            if not a.exists():continue
            start=int((dest/'start.ns').read_text())
            try:
                row=accept(key,a.read_text().strip(),dest,start)
                row['written_ns']=a.stat().st_mtime_ns
            except Exception as ex: row={'key':key,'failure':str(ex)}
            (dest/'record.json').write_text(json.dumps(row,indent=2)+'\n')
            print(key,'done',row.get('failure',''),flush=True);pending.remove(key)
        if time.time()-root.stat().st_mtime>180:raise TimeoutError(pending)
        time.sleep(.015)
if __name__=='__main__' and len(sys.argv)==2:watch(sys.argv[1])
