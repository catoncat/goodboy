"""Compare checked VM interpreters with one form of forwarding disabled."""
import argparse
import json
from pathlib import Path
import random
import resource
import statistics
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def child_time():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def variants_for(source):
    if 'if k >= 7u' in source:
        # Initial producer annotations, recoverable from vm-inline.patch.
        start = source.index('            if k >= 7u')
        end = source.index('            ops[n] = k;', start)
        return {'separate': source[:start] + source[end:], 'paired': source}
    # Keep the rest of the block assembler identical. Every set now uses
    # its own dispatch and the result travels via the normal operand stack.
    start = source.index('        if op == 2u && m > base')
    end = source.index('        var rhs = 0u;', start)
    return {'separate_set': source[:start] + source[end:], 'block': source}


def evaluate(cc, folder, baseline, laps, work):
    rng = random.Random(413871)
    data = {}
    for group, loops in [('jobs',50000), ('changes',37001), ('jobs',22761), ('changes',58113)]:
        apps = {}
        source = (folder/group/'vm.boy').read_text()
        variants = variants_for(source)
        candidate = next(reversed(variants))
        if baseline:
            variants['v04'] = (baseline/group/'vm.boy').read_text()
        for name, code in variants.items():
            app = work/name
            src = app.with_suffix('.boy')
            src.write_text(code)
            subprocess.run([cc, 'release', app, src], check=True, timeout=60)
            apps[name] = app
        orders = [list(apps) for _ in range(laps+1)]
        for order in orders:
            rng.shuffle(order)
        timing = {name: [] for name in apps}
        for step, order in enumerate(orders):
            batch = ''.join(f'vm {rng.getrandbits(32)} {loops}\n' for _ in range(5)).encode()
            expected = None
            for name in order:
                before = child_time()
                answer = subprocess.check_output([apps[name]], input=batch, timeout=20)
                elapsed = child_time()-before
                if expected is None:
                    expected = answer
                assert expected == answer and len(answer.splitlines()) == 5
                if step:
                    timing[name].append(round(elapsed * 1e6 / 5, 2))
        label = f'{group}-{loops}'
        data[label] = timing
        for name, sample in timing.items():
            if name == candidate:
                continue
            ratio = [a/b for a,b in zip(sample, timing[candidate], strict=True)]
            print(label, name, 'vs', candidate, f'{statistics.median(ratio):.3f}x',
                  f'{sum(x>1 for x in ratio)}/{laps} wins', flush=True)
    return data


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--compiler', type=Path, default=ROOT/'build/goodboy')
    p.add_argument('--fighter', type=Path, default=ROOT/'fighters/goodboy')
    p.add_argument('--baseline', type=Path, help='fighters/goodboy from the frozen 0.4 research archive')
    p.add_argument('--laps', type=int, default=7)
    p.add_argument('--out', type=Path)
    args = p.parse_args()
    with tempfile.TemporaryDirectory(prefix='vm41-') as d:
        results = evaluate(args.compiler.resolve(), args.fighter, args.baseline, args.laps, Path(d))
    if args.out:
        with args.out.open('x') as f:
            json.dump(results, f, indent=1)
            f.write('\n')
