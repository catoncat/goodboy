"""Independent generated expression trees for the example interpreter."""
from pathlib import Path
import random
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
cc = Path(sys.argv[1] if len(sys.argv)>1 else root/'build/goodboy').resolve()
rng = random.Random(0x6320728)

def wrap(x):
    return (x + (1<<63)) % (1<<64) - (1<<63)

def expr(depth):
    if depth == 0 or rng.randrange(5) == 0:
        value = rng.randrange(-999, 1000)
        return str(value), value
    left, a = expr(depth-1)
    right, b = expr(depth-1)
    op = rng.choice('+-*/%' if b else '+-*')
    q = 0 if not b else (abs(a)//abs(b)) * (-1 if (a<0) != (b<0) else 1)
    value = {'+':a+b, '-':a-b, '*':a*b, '/':q, '%':a-q*b}[op]
    return f'({left} {op} {right})', wrap(value)

pairs = [expr(6) for _ in range(300)] + [
    (' 2 + 3 * (9 - 4)', 17), ('8/2/2', 2), ('1--3', 4),
    ('-7%3', -1), ('7%-3', 1), ('1/0','error at byte 1'),
    ('2 +', 'error at byte 3'), ('(1', 'error at byte 2'),
    ('9223372036854775807 + 1', -(1<<63)), ('2+2', 4)]
with tempfile.TemporaryDirectory() as tmp:
    app = Path(tmp)/'calculator'
    for mode in ('build','release'):
        subprocess.run([cc,mode,app,root/'examples/calc.boy'],check=True,timeout=30)
        data = ''.join(s+'\n' for s,_ in pairs)
        out = subprocess.check_output([app],input=data,text=True,timeout=30)
        assert out.splitlines() == [str(v) for _,v in pairs], mode
print(f'calculator: {len(pairs)} lines matched in both builds')
