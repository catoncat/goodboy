"""Pack decisions in question order, low bit first. No explanations enter the channel."""
import random,re,sys
from pathlib import Path
p=Path(sys.argv[1])
def read(name):
    s=(p/(name+'.txt')).read_text().strip()
    assert re.fullmatch('[01]{32}',s)
    return list(map(int,s))
def save(name,x):
    (p/(name+'.bin')).write_bytes(sum(bit<<i for i,bit in enumerate(x)).to_bytes(4,'little'))
rng=random.Random(98817)
bits=read('direct')
save('direct',bits)
save('language',read('language'))
save('random',[rng.randrange(2) for _ in bits])
rng.shuffle(bits)
save('shuffle',bits)
(p/'empty.bin').write_bytes(b'')
