"""Compare exact online programs for parcels, with and without undo.

From the checkout run nice -n 12 python3 -B tools/remember/coordinate_bench.py --record.
Without --record this prints the saved measurements and does not rebuild.
"""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import platform
from random import Random
from statistics import geometric_mean, median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic_ns, process_time_ns

import coordinates as co
from discover import CC, application, dig, run, sha
from future import synth, compile_program
from parcels import (CONTRACT, LEFT, RIGHT, WEIGHTS, MASK, POP, QUERY, baseline_program,
                     check, direct, encode, factor_identity, hand_program, histories, linear)
from stability import primitive_rows

OUT = co.ROOT / 'evidence/memory'
ROUNDS = 8
SEED = 740319
SIZES = (17011, 28019, 40193, 57347, 73243, 89131)
DISTRIBUTIONS = ('uniform', 'heavy', 'runs')


def gcd_plan(m):
    # For the single primitive row of this contract, find Bezout coefficients
    # independently of the searched elimination. These prove that the mass
    # can be recovered from response values as well as the other way round.
    steps = primitive_rows(m)
    check(len(steps) == 1, 'parcel control requires a single primitive row')
    scales, primitive = steps[0]
    d, coefficients = 0, []
    for value in primitive:
        u, v = d, value
        a, b, c, e = 1, 0, 0, 1
        while v:
            q = u // v
            u, v, a, b, c, e = v, u - q * v, c, e, a - q * c, b - q * e
        coefficients = [x * a for x in coefficients] + [b]
        d = u
    check(d == 1, primitive)
    return dict(add=[[x] for x in scales], read=[[x] for x in primitive], project=[coefficients])


def programs(contract):
    m = contract.m
    plans, times = {}, {}
    for name, make in (
        ('natural', lambda: co.factor(m, range(len(m)))),
        ('old', lambda: synth(contract)),
        ('gcd', lambda: gcd_plan(m)),
        ('learned', lambda: co.synthesize(m)),
    ):
        cpu, wall = process_time_ns(), monotonic_ns()
        p = plans[name] = make()
        times[name] = dict(cpu_ns=process_time_ns() - cpu, wall_ns=monotonic_ns() - wall)
        if name != 'old':
            co.proof(m, p)
        factor_identity(contract, p)
    sources = {
        'natural': co.emit(contract, plans['natural']),
        'old': compile_program(contract, plans['old']),
        'hist': baseline_program(contract.undo),
        'hand': hand_program(contract.undo),
        'gcd': co.emit(contract, plans['gcd']),
        'learned': co.emit(contract, plans['learned']),
        'table': co.emit(contract, plans['learned'], inline=False),
    }
    counters = {k: len(p['add'][0]) for k, p in plans.items()}
    counters.update(hist=len(m), hand=1, table=counters['learned'])
    return sources, dict(plans=plans, synthesis=times, counters=counters, matrix=m)


def moments(row):
    """Independent exact oracle, using unordered products and weighted indices.

    The product part is (mass^2 - sum of squares)/2. The extra charge of
    each parcel is its weight times the number of parcels to its right.
    Division is performed on an even, unbounded Python integer before masking.
    """
    mass = squares = indexed = 0
    stack = bytearray()
    answers = []

    def observe():
        pair_product = (mass * mass - squares) // 2
        answers.append((pair_product + (len(stack) - 1) * mass - indexed) & MASK)

    for op in row:
        if op == QUERY:
            observe()
        elif op == POP:
            if stack:
                w = stack.pop()
                mass -= w
                squares -= w * w
                indexed -= len(stack) * w
        else:
            mass += op
            squares += op * op
            indexed += len(stack) * op
            stack.append(op)
    observe()
    return answers


def stream(rows, short=False):
    raw, expected = bytearray(), bytearray()
    counts = dict(lines=0, pushes=0, pops=0, queries=0)
    for row in rows:
        answers = moments(row)
        check(answers == linear(row), ('mass check', len(row)))
        if short:
            check(answers == direct(row), ('ordered pairs', row))
        raw.extend(encode(row))
        expected.extend(''.join(f'{value}\n' for value in answers).encode())
        counts['lines'] += 1
        counts['pops'] += row.count(POP)
        counts['queries'] += row.count(QUERY)
        counts['pushes'] += len(row) - row.count(POP) - row.count(QUERY)
    counts.update(stdin=sha(raw), answer=sha(expected), input_bytes=len(raw),
                  outputs=counts['queries'] + counts['lines'])
    return (bytes(raw), bytes(expected)), counts


def correctness(undo, work, apps):
    short = histories(WEIGHTS, 6)
    check(len(short) == 5461, len(short))
    mixed = histories(WEIGHTS + (QUERY,) + ((POP,) if undo else ()), 4)
    if undo:
        mixed += [h + (QUERY, POP, QUERY, 1, QUERY) for h in (LEFT, RIGHT)]
    (data, answers), meta = stream(short + mixed, short=True)
    meta['append_histories'] = len(short)
    meta['mixed_histories'] = len(mixed)
    wrap = (4,) * 22000 + (QUERY,)
    if undo:
        # Cross back below the wrap boundary, then pop to and past zero.
        wrap += (POP,) * 2000 + (QUERY,) + (POP,) * 20001 + (QUERY, 3, 2)
    (large, target), extra = stream([wrap])
    check(int(target.splitlines()[0]) == 10 * 22000 * 21999 & MASK, 'overflow')
    extra['answers'] = target.decode().splitlines()
    for app in apps.values():
        run(app, work, data + large, answers + target)
    return dict(short=meta, overflow=extra)


def long_rows(undo, mode, seed):
    # The same random weight stream is used for both contracts. The undo
    # contract replaces selected pushes with pops, leaving queries in place.
    for line, size in enumerate(SIZES):
        weights = Random(seed + line)
        edits = Random(seed + 1000 + line)
        row = []
        for i in range(size):
            if i % 16001 == 0:
                row.append(QUERY)
            if mode == 'uniform':
                weight = weights.randrange(1, 5)
                pop = edits.randrange(5) == 0
            elif mode == 'heavy':
                weight = 4 if weights.randrange(100) < 93 else weights.randrange(1, 4)
                pop = edits.randrange(13) == 0
            elif mode == 'runs':
                weight = 1 + (i // 257 + line) % 4
                pop = i % 173 >= 112
            else:
                raise ValueError(mode)
            row.append(POP if undo and pop else weight)
        yield row


def measure(work, apps, sample, seed):
    """One child at a time with immutable stdin, full stdout comparison."""
    data, expected = sample
    stdin = work / 'long.stdin'
    stdin.write_bytes(data)

    def once(label):
        with stdin.open('rb') as src, (work/'long.stdout').open('w+b') as out:
            start = monotonic_ns()
            p = subprocess.Popen([apps[label]], stdin=src, stdout=out)
            _, status, usage = os.wait4(p.pid, 0)
            elapsed = monotonic_ns() - start
            p.returncode = os.waitstatus_to_exitcode(status)
            out.seek(0)
            check(p.returncode == 0 and out.read() == expected, ('output', label, p.returncode))
        return dict(cpu_us=round(1e6 * (usage.ru_utime + usage.ru_stime)),
                    wall_ns=elapsed,
                    rss_bytes=usage.ru_maxrss * (1 if sys.platform == 'darwin' else 1024))

    order = list(apps)
    rng = Random(seed)
    warmup = {label: once(label) for label in order}
    orders, runs = [], {name: [] for name in order}
    for i in range(ROUNDS):
        if i % 2:
            order.reverse()
        else:
            rng.shuffle(order)
        orders.append(order.copy())
        for label in order:
            runs[label].append(once(label))
    return dict(order=orders, warmup=warmup, runs=runs)


def ratios(runs, base, name, metric='cpu_us'):
    return [x[metric] / y[metric] for x, y in zip(runs[base], runs[name], strict=True)]


def execute(undo, work):
    text = CONTRACT.read_text()
    if undo:
        text = text.replace('allow append', 'allow append, undo')
    contract = co.Contract(text)
    sources, result = programs(contract)
    builds, apps = {}, {}
    by_source = defaultdict(list)
    for label, src in sources.items():
        apps[label], builds[label] = application(work, label, src)
        by_source[builds[label]['source']].append(label)
    result.update(source=text, builds=builds, same_source=[x for x in by_source.values() if len(x) > 1],
                  verified=correctness(undo, work, apps), samples={})
    for index, mode in enumerate(DISTRIBUTIONS):
        seed = SEED + 10000 * index
        sample, counts = stream(long_rows(undo, mode, seed))
        measured = measure(work, apps, sample, seed)
        result['samples'][mode] = dict(seed=seed, sizes=SIZES, counts=counts, **measured)
    return result


def report(data):
    yield (f"{data['compiler']} {data['system']}, nice {data['nice']}. "
           f"One warm-up, then {data['rounds']} serial shuffled/reversed rounds per distribution.")
    yield "CPU and wall times in microseconds per process including input and output. RSS in KiB."
    yield "Ratios use medians of paired times. Wins count strict CPU wins over the baseline."
    for key, case in data['cases'].items():
        ok = case['verified']
        yield (f"\n{key}: {ok['short']['append_histories']} append histories through length 6, "
               f"{ok['short']['mixed_histories']} mixed histories, overflow {ok['overflow']['answers']}")
        yield f"Identical source groups {case['same_source']}. Timing differences within groups are noise."
        yield "program   counters   source_B    exe_B   build_CPU   build_wall  build_RSS  derive_CPU"
        for name, item in case['builds'].items():
            s = case['synthesis'].get(name, {})
            timing = f"{s['cpu_ns']/1000:10.2f}" if s else '         -'
            b = item['build']
            yield (f"{name:9} {case['counters'][name]:8} {len(item['text'].encode()):10} "
                   f"{item['bytes']:8} {b['cpu_us']:11} {b['wall_ns']/1000:12.1f} "
                   f"{b['rss_bytes']/1024:10.1f} {timing}")
        for mode, sample in case['samples'].items():
            runs = sample['runs']
            counts = sample['counts']
            yield (f"{mode}: {counts['pushes']} pushes, {counts['pops']} pops, "
                   f"{counts['queries']} queries, {counts['lines']} lines")
            yield "program    CPU_us   wall_us   RSS_KiB    hist/CPU   hist/wall    CPUwins"
            for name, values in runs.items():
                cpu, wall, rss = (median(v[field] for v in values)
                                  for field in ('cpu_us', 'wall_ns', 'rss_bytes'))
                r = ratios(runs, 'hist', name)
                w = ratios(runs, 'hist', name, 'wall_ns')
                yield (f"{name:9} {cpu:7.1f} {wall/1000:9.1f} {rss/1024:9.1f} "
                       f"{median(r):11.4f} {median(w):11.4f} {sum(v > 1 for v in r):5}/{len(r)}")
        for base in ('hist', 'old', 'hand', 'natural', 'gcd', 'table'):
            paired = [ratios(r['runs'], base, 'learned') for r in case['samples'].values()]
            wall = [ratios(r['runs'], base, 'learned', 'wall_ns') for r in case['samples'].values()]
            yield (f"{base}/learned equal-weight CPU {geometric_mean(map(median, paired)):.4f} "
                   f"wall {geometric_mean(map(median, wall)):.4f}  "
                   f"CPU by distribution {[round(median(r),4) for r in paired]}, "
                   f"wins {[sum(v > 1 for v in r) for r in paired]} of {data['rounds']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    path = OUT / 'coordinates.json'
    if not args.record:
        print('\n'.join(report(json.loads(path.read_bytes()))))
        return
    if not __debug__:
        raise SystemExit('Keep the proof assertions enabled')
    files = [Path(__file__).resolve(), CONTRACT, *[co.HERE/name for name in
             ('coordinates.py', 'stability.py', 'parcels.py')], co.ROOT/'tools/intent42/future.py',
             co.ROOT/'tools/intent42/front.py', co.ROOT/'tools/raw42/discover.py',
             co.ROOT/'tools/mag42/compare.py', CC, CC.with_name('goodboy-cc')]
    data = dict(compiler=subprocess.check_output([CC, '--version'], text=True).strip(),
                system=platform.platform(), nice=os.getpriority(os.PRIO_PROCESS, 0), rounds=ROUNDS,
                files={str(p.relative_to(co.ROOT)): dig(p) for p in files}, cases={})
    for name, undo in [('append', False), ('undo', True)]:
        with TemporaryDirectory(prefix='gb-coordinate-') as tmp:
            data['cases'][name] = execute(undo, Path(tmp))
    check(all(dig(co.ROOT/p) == expected for p, expected in data['files'].items()), 'source changed')
    log = '\n'.join(report(data)) + '\n'
    path.write_text(json.dumps(data, indent=1)+'\n')
    (OUT/'coordinates.log').write_text(log)
    for name, file in [('append', 'learned-parcels.boy'), ('undo', 'learned-undo.boy')]:
        (OUT/file).write_text(data['cases'][name]['builds']['learned']['text'])
    print(log, end='')


if __name__ == '__main__':
    main()
