"""Diagnostic only. Overlap off-clock edits, never builds. Use unmodified bench.loop."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory


def report(data):
    for name, samples in data.items():
        assert len(samples) == 9 and all(len(r) == 11 for r in samples)
        times = [sum(e['ns'] for e in r)/1e6 for r in samples]
        cpu = [sum(e['cpu'] for e in r)/1e6 for r in samples]
        print(f'{name} 11-loop wall ms', *(f'{t:.1f}' for t in times))
        print(f'{name} 11-loop CPU ms ', *(f'{t:.1f}' for t in cpu))
        cold = [r[0]['ns']/1e6 for r in samples]
        warm = [e['ns']/1e6 for r in samples for e in r[1:]]
        print(f'Median wall {median(times):.2f}, CPU {median(cpu):.2f}, '
              f'first {median(cold):.2f}, warm {median(warm):.2f}, max {max(warm+cold):.2f} ms')
    last = list(data)[-1]
    for other in list(data)[:-1]:
        for measure in ['ns', 'cpu']:
            ratio = [sum(x[measure] for x in a)/sum(x[measure] for x in b) for a,b in
                     zip(data[other],data[last],strict=True)]
            print(f'{other}/{last}, {measure}, paired median {median(ratio):.3f}x, '
                  f'{sum(v>1 for v in ratio)}/{len(ratio)} wins')


def run(upstream, kits, output):
    sys.path.insert(0, str(upstream.resolve()))
    from engine import bench, place

    class Probe(bench.Fighter):
        def ask(self, *args, **kwargs):
            row = super().ask(*args, **kwargs)
            self.cpu = row['cpu']
            return row

    def edit(fighter):
        fighter.edit(number)
        fighter.number = number

    with TemporaryDirectory() as tmp, ThreadPoolExecutor(max_workers=3) as pool:
        root = Path(tmp)
        place.compile_clock(root, False)
        cards = bench.load()
        fighters = {}
        for spec in kits:
            name, path = spec.split('=',1)
            key = name+'-native'
            fighters[name] = Probe(root/name, key, cards[key], {'goodboy':str(Path(path).resolve())},
                                   root, False, {}, lambda *a,**kw: None)
        assert len(fighters)==3 and bench.LOOPS==11
        data = {name:[] for name in fighters}
        order = list(fighters)
        for rnd in range(9):
            for key,f in fighters.items():
                f.dev.fresh()
                data[key].append([])
            for step in range(bench.LOOPS):
                number = bench.salt(rnd,step)
                list(pool.map(edit, fighters.values()))
                # The three edits and their mandatory sleeps have now ended.
                # The clock covers the exact loop command including 24 answers.
                for key in order:
                    f = fighters[key]
                    elapsed = f.loop(None)
                    data[key][-1].append({'ns':elapsed, 'cpu':f.cpu})
                order = order[1:]+order[:1]
            print('round',rnd+1, *(round(sum(row['ns'] for row in data[k][-1])/1e6,1) for k in data),flush=True)
        for f in fighters.values():
            f.close()
    output.write_text(json.dumps(data,indent=1)+'\n')
    return data


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--upstream',type=Path)
    p.add_argument('--kits',nargs=3)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--out',type=Path)
    group.add_argument('--read',type=Path)
    opts=p.parse_args()
    if opts.out and not (opts.upstream and opts.kits):
        p.error('specify --upstream and three --kits in the order of comparison')
    report(json.loads(opts.read.read_bytes()) if opts.read else run(opts.upstream,opts.kits,opts.out))
