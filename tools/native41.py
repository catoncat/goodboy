"""Measure fresh and edited Linux builds on an independent, multi-file CLI."""
import argparse
from pathlib import Path
import random
import resource
from statistics import median
import subprocess
from tempfile import TemporaryDirectory
import json


def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def run(cc, root):
    caller = root/'input.boy'
    helper = root/'price.boy'
    rng = random.Random(79199)
    app = root/'edited'
    cache = root/'edited.gbo'
    source = ('fn main() { print(show(price(QUANTITY, RETAIL))); }\n',
              'fn price(q: int, unit: int) -> int { return q * unit + SHIPPING; }\n')
    rows = []
    def compile_app(dst, result):
        before = cpu()
        subprocess.run([cc, 'build', dst, caller, helper], check=True)
        cost = round((cpu()-before)*1e6)
        got = subprocess.check_output([dst], text=True)
        assert got == f'{result}\n', (result,got)
        return cost
    for i in range(17):
        quantity, retail, shipping = (rng.randrange(1,100000) for _ in range(3))
        caller.write_text(source[0].replace('QUANTITY',str(quantity)).replace('RETAIL',str(retail)))
        helper.write_text(source[1].replace('SHIPPING',str(shipping)))
        expect = quantity*retail+shipping
        cold = root/f'clean{i}'
        options = [('clean',cold), ('edited',app)]
        rng.shuffle(options)
        row = {k:compile_app(dst,expect) for k,dst in options}
        if i:
            assert cache.samefile(first_object), 'integer edits lost object reuse'
            rows.append(row)
        else:
            first_object = root/'first.o'
            first_object.hardlink_to(cache)
    helper.write_text(helper.read_text().replace(' + ', ' - '))
    compile_app(app, quantity*retail-shipping)
    assert not cache.samefile(first_object), 'operator edit must recompile'
    cache.unlink()
    compile_app(app, quantity*retail-shipping)
    assert cache.is_file()
    print('17 input triples matched on clean and edited paths. Operator edit and cache deletion recompiled.')
    print('CPU medians in us', {key:median(r[key] for r in rows) for key in rows[0]})
    ratios = [r['clean']/r['edited'] for r in rows]
    print(f'Paired speedup {median(ratios):.3f}x, {sum(r>1 for r in ratios)}/{len(rows)} faster')
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    args = parser.parse_args()
    with TemporaryDirectory(prefix='goodboy-edits-') as folder:
        data = run(args.compiler.resolve(), Path(folder))
    with args.out.open('x') as output:
        json.dump(data, output, indent=2)
        output.write('\n')
