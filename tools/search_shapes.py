"""Synthesize a shared, parameterized method for four mutable object types.

The grammar has four state operators and two readouts. Fit from transition
examples, then require matching expression trees for the four original methods.
The timed evaluator executes compiled Goodboy, including allocation and dispatch.
"""
from itertools import permutations, product
from pathlib import Path
from statistics import median, geometric_mean
import argparse, json, random, subprocess, tempfile, time

ROOT = Path(__file__).resolve().parents[1]
JOBS = ROOT/'fighters/goodboy/jobs'
MASK = 2**32-1
PROBES = [(0,0), (1,2), (MASK,13), (0xaabbbccc,0x1234589a), (91,11)]
CONTROLS = list(product((0,5), (0,1), (0,1), (0,1), (1,31), (0,3,5), (0,1)))

def target(s,x):
    a, b, c, d = (s+x)&MASK, ((s^x)*31)&MASK, (((s<<5)|(s>>27))+x)&MASK, (s+1)&MASK
    return [(a,a>>3), (b,b>>5), (c,c), (d,d*x&MASK)]

def apply(order, cfg, s, x, symbolic=False):
    rot, xor, add, inc, mul, shift, prod = cfg
    for op in order:
        if op=='r' and rot: s = ('rot5',s) if symbolic else (s<<rot | s>>(32-rot)) & MASK
        if op=='x' and xor: s = ('xor',s,'x') if symbolic else s^x
        if op=='a' and add: s = ('add',s,'x') if symbolic else (s+x) & MASK
        if op=='a' and inc: s = ('add',s,1) if symbolic else (s+1) & MASK
        if op=='m' and mul!=1: s = ('mul',s,mul) if symbolic else s*mul & MASK
    out = (('shr',s,shift) if symbolic else s>>shift) if shift else s
    if prod: out = ('mul',out,'x') if symbolic else out*x & MASK
    return s, out

def schedules():
    expected = [('add','s','x'), ('mul',('xor','s','x'),31),
                ('add',('rot5','s'),'x'), ('add','s',1)]
    # A perfect fit on samples is not enough. Remove identities and require
    # both resulting expression trees to be exactly the reference trees.
    semantics = list(zip(expected,[('shr',expected[0],3),('shr',expected[1],5),
                                  expected[2],('mul',expected[3],'x')]))
    probes = list(zip(*(target(*p) for p in PROBES)))
    for seq in permutations('rxam'):
        modes = [None]*4
        for cfg in CONTROLS:
            got = tuple(apply(seq,cfg,*p) for p in PROBES)
            if got in probes:
                k = probes.index(got)
                if apply(seq,cfg,'s','x',True) == semantics[k]:
                    modes[k] = cfg
        if all(modes):
            yield ''.join(seq), modes

def render(order, modes, width, changed=False):
    body = dict(r='v = v << d.rot | v >> ((0u-d.rot)&31);',
                x='v ^= x & (0u-d.flip);',
                a='v += (x & (0u-d.add)) + d.inc;',
                m='v *= d.mul;')
    ops = '\n    '.join(body[k] for k in order)
    modes = list(modes)
    if changed:
        modes.append((*modes[0][:5],1,0))
        ops += '\n    if (d.shift == 1) v ^= s->state >> 7;'
    table = ',\n        '.join('{'+','.join(map(str,row))+'}' for row in modes)
    return f'''typedef struct {{ {width} rot, flip, add, inc, mul, shift, prod; }} Mode;
typedef struct Shape Shape;
typedef U (*Hit)(Shape *, U);
struct Shape {{ Hit hit; U state; Mode d; }};

static U shape_hit(Shape *s, U x) {{
    Mode d = s->d;
    U v = s->state;
    {ops}
    s->state = v;
    return (v >> d.shift) * (d.prod ? x : 1u);
}}

job shapes(x, steps) {{
    static const Mode modes[] = {{
        {table}
    }};
    vec Shape objects(1024);
    each i in 1024 {{
        roll(&x);
        objects[i] = (Shape){{shape_hit, x, modes[{'x % 5' if changed else 'x >> 30'}]}};
    }}
    each step in steps {{
        Shape *s = &objects[(x >> 12) & 1023];
        U hit = s->hit(s, x);
        roll(&x);
        x ^= hit;
    }}
    each j in 1024 {{
        Shape *s = &objects[j];
        x = x * 33 + s->hit(s, 1);
    }}
    return x;
}}
'''

def rename(src, prefix):
    for word in ('Shape','Hit','Mode','shape_hit','shapes'):
        src = src.replace(word, prefix+word)
    return src

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cc',type=Path,default=ROOT/'build/goodboy')
    ap.add_argument('--out',type=Path,required=True,help='write candidates and timings into a separate folder')
    args = ap.parse_args()
    choice = dict(schedules())
    candidates = {seq+w:render(seq, modes, w) for seq,modes in choice.items() for w in 'BU'}
    print(f'{len(CONTROLS)} parameter vectors x 24 orders, {len(choice)} valid schedules, {len(candidates)} programs')
    baseline = (JOBS/'shapes.boy').read_text()
    rng = random.Random(328881)
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        def compile(src):
            ra = root/'program.boy'
            ra.write_text(src)
            subprocess.run([args.cc,'release',root/'app',JOBS/'aux.boy',ra],check=True)
            return subprocess.Popen([root/'app'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        def benchmark(src, lengths, cycles):
            process = compile(baseline + ''.join(rename(s,k) for k,s in src.items()))
            groups = {}
            try:
                for length in lengths:
                    names = ['',*src]
                    groups[length] = {'base' if not k else k:[] for k in names}
                    for rep in range(cycles+1):
                        seed = rng.getrandbits(32)
                        rng.shuffle(names)
                        seen = set()
                        for k in names:
                            q = f'{k}shapes {seed} {length}\n'
                            start = time.perf_counter_ns()
                            process.stdin.write(q)
                            process.stdin.flush()
                            got = process.stdout.readline().strip()
                            elapsed = time.perf_counter_ns()-start
                            if len(got)!=8: raise ValueError((q,got))
                            seen.add(got)
                            if rep: groups[length][k or 'base'].append(elapsed)
                        if len(seen)!=1: raise ValueError('incorrect transition')
            finally:
                process.stdin.close()
                if process.wait(timeout=10): raise ValueError('runner failed')
            return groups
        def speeds(groups):
            return {name:geometric_mean(median(row['base'])/median(row[name]) for row in groups.values())
                    for name in next(iter(groups.values()))}
        train = benchmark(candidates,[66049,147011,229997],7)
        by_speed = speeds(train)
        winner = max(candidates,key=by_speed.get)
        print('training ratios', {k:round(v,3) for k,v in by_speed.items()})
        test = benchmark({winner:candidates[winner]},[8191,98317,351173,500000],11)
        print('frozen choice',winner, 'holdout speedup',round(speeds(test)[winner],3))
        for n,row in test.items():
            print(n,*(f'{k} {median(v)/1e6:.4f} ms' for k,v in row.items()))
        args.out.mkdir(exist_ok=True,parents=True)
        (args.out/'shapes.boy').write_text(candidates[winner])
        (args.out/'changed.boy').write_text(render(winner[:-1],choice[winner[:-1]],winner[-1],True))
        (args.out/'shapes.json').write_text(json.dumps(dict(train=train,test=test,winner=winner),indent=1)+'\n')
if __name__=='__main__': main()
