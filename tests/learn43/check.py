"""Compare semantic results and attempt counts. Machine-dependent times are not golden."""
from banks import *
def match(a,b,omit=()):
    def table(src):
        return [{k:v for k,v in row.items() if k not in omit} for row in csv.DictReader(src.open())]
    x,y=table(a),table(b)
    assert len(x)==len(y),(a,len(x),len(y))
    for i,(u,v) in enumerate(zip(x,y)):
        if u!=v:raise AssertionError((a,i,u,v))
def verify(d):
    for bank in range(1,8):
        assert (d/f'bank{bank}.csv').read_bytes()==(E/f'bank{bank}.csv').read_bytes()
    for bank in range(1,5):
        at=f'native/{bank}/detail.csv'
        match(d/at,E/at,['cpu_us'])
    for p in (d/'native/memory').glob('*.db'):
        assert p.read_bytes()==(E/'native/memory'/p.name).read_bytes(),p.name
    for p in (d/'audit').glob('*.csv'):
        match(p,E/'audit'/p.name,['ms'])
    for p in (d/'channel-eval').glob('*.csv'):
        match(p,E/'channel-eval'/p.name,['cold_ms','cpu1','cpu2','cpu3'])
    for folder in ('followup','replication','shrink','integration'):
        for p in (E/folder).iterdir():
            product=d/folder/p.name
            if p.suffix=='.csv' and p.name!='timing.csv':
                match(product,p,['cpu_ms','setup_us','pass50','pass75','pass100'])
            if p.suffix in ('.bin','.boy','.txt'):
                assert p.read_bytes()==product.read_bytes(),p.name
    for sub in (E/'eval').iterdir():
        if not (d/sub.name/'detail.csv').is_file():continue
        match(d/sub.name/'detail.csv',sub/'detail.csv',['cpu_us'])
    if (d/'products/verified.csv').is_file():
        match(d/'products/verified.csv',E/'products/verified.csv',['executable_bytes'])
    print('Verified banks, snapshots, attempts, decisions, interventions and independent verdicts')
if __name__=='__main__':verify(Path(sys.argv[1]).resolve())
