"""Minimized key-translation counterexample. This is a development test."""
import json, random, tempfile, sys
from pathlib import Path
from statistics import median
from lab import Lab,Batch,controls,source_digest

def run(frozen):
    r=json.loads(frozen.read_bytes())['results']['0']
    w=r['policies']['raw']['winner']
    with tempfile.TemporaryDirectory() as d:
        lab=Lab(Path(d))
        batch=[Batch(hex(base),[base+10000+6*((i*97)%24576) for i in range(24576)],0)
               for base in [0,0xc0000000]]
        votes=[(x>w['cut'])^w['flip'] for x in lab.observe(batch,2,w['code'])]
        assert votes==[0,1] and all(b.varied==0x3fffe for b in batch)
        t=lab.measure(0,batch,{**controls(0),'raw':w},17,random.Random(444))
        t.update(freeze=source_digest(frozen),varied=[b.varied for b in batch],votes=votes)
        for i,b in enumerate(batch):
            print(b.name,b.w,hex(b.varied),'vote',votes[i],
                  {k:round(median(vals[i])/1000,2) for k,vals in t['ns'].items()})
        return t

if __name__=='__main__':
    t=run(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(t)+'\n')
