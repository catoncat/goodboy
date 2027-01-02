from learn import learn,emit
from judge import Check
import tempfile,subprocess
from pathlib import Path
def smoke():
    for fee in [1,-3,2**31]:
        def value(w): return fee*sum(w[i:i+3]==(0,1,0) for i in range(len(w)-2))
        def step(s,c):
            tail=s+(c,)
            return tail[-2:],int(tail==(0,1,0))*fee
        for policy in ['guided','breadth','random']:
            a=learn(2,value,Check(2,(),step,policy=='guided'),policy)
            print(fee,policy,a['status'],len(a.get('machine',[])))
            if policy=='guided':
                src,info=emit(a['machine'])
                with tempfile.TemporaryDirectory() as d:
                    p=Path(d)/'app.boy'
                    p.write_text(src)
                    subprocess.run(['build/goodboy','release',str(p)+'.exe',p],check=True)
                    assert subprocess.check_output([str(p)+'.exe'],input=b'01010\n')==f'{fee*2&0xffffffff}\n'.encode()
    from overflow import make
    k,ask,s,step=make()
    a=learn(k,ask,Check(k,s,step))
    print('negative',a['status'],a['metrics'])
    assert a['status'].startswith('limit-')
if __name__=='__main__': smoke()
