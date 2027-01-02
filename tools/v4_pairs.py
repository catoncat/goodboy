"""Replay or measure ordered ablations. Each process must answer every seed."""
import argparse
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from duel import measure

ROOT = Path(__file__).resolve().parents[1]


def compare(clock, binaries, jobs, rounds):
    sizes = dict(line.split(' ',1) for line in (ROOT/'tests/sizes.txt').read_text().splitlines())
    answers = json.loads((ROOT/'evidence/v3/v7.json').read_bytes())['answers']
    assert len(set(p.name for p in binaries)) == len(binaries)
    result = {}
    with TemporaryDirectory() as folder:
        for job in jobs:
            queries = [f'{job} {2774813107+i*7919} {sizes[job]}' for i in range(24)]
            times = result[job] = {p.name: [] for p in binaries}
            for i in range(rounds):
                for app in (binaries if i % 2 else binaries[::-1]):
                    sample = measure(clock, Path(folder), app, queries, answers[job], .035)
                    times[app.name].append(sample['ns'])
    return result


def report(result):
    for job, row in result.items():
        first = next(iter(row))
        print(f'{job} | first={first} | median us | paired speed ratio | wins')
        for name, values in row.items():
            if name == first:
                print(f'  {name:10} {median(values)/1000:9.2f} reference')
                continue
            pairs = [a/b for a,b in zip(row[first],values,strict=True)]
            print(f'  {name:10} {median(values)/1000:9.2f} {median(pairs):7.3f} '
                  f'{sum(x>1 for x in pairs)}/{len(pairs)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clock',type=Path)
    parser.add_argument('--programs',type=Path,nargs='+')
    parser.add_argument('--jobs',nargs='+')
    parser.add_argument('--rounds',type=int,default=8)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--read',type=Path,nargs='+')
    action.add_argument('--out',type=Path)
    args = parser.parse_args()
    if args.read:
        for name in args.read:
            print(name.name)
            report(json.loads(name.read_bytes()))
    else:
        if not args.clock or len(args.programs or []) < 2 or not args.jobs or args.rounds < 1:
            parser.error('supply a clock, two or more programs, jobs and at least one round')
        data = compare(args.clock.resolve(), [p.resolve() for p in args.programs],
                       args.jobs, args.rounds)
        with args.out.open('x') as f:
            json.dump(data, f, indent=2)
            f.write('\n')
        report(data)
