#!/usr/bin/env python3
"""Rebuild two held-out Goodboy applications with frozen ordering policies."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from random import Random
from statistics import geometric_mean, median
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RELEASE = ROOT / 'build'
sys.path.insert(1, str(ROOT / 'tools'))
from mag42.compare import digest, invoke
from client import generate
from evolve import ACTIONS, check_source

LABELS = ('release', 'named', 'named+', 'raw', 'raw+', 'bank', 'bank+')
ROUNDS = 8


def setup(work, task, label, winner):
    left, right = ACTIONS[task]
    code = winner['code']
    if not 0 < len(code) <= 56 or not all(0 <= v < 2**32 for v in code):
        raise ValueError(f'invalid frozen program for {task}/{label}')
    kit = work / f'kit-{task}-{label}'
    lib = kit / 'lib'
    lib.mkdir(parents=True)
    for item in ('goodboy', 'goodboy-cc', 'include'):
        (kit / item).symlink_to(RELEASE / item)
    for obj in (RELEASE / 'lib').glob('*.o'):
        if obj.name != 'order.o':
            (lib / obj.name).symlink_to(obj)
    header = kit / 'candidate.h'
    header.write_text(
        'static const uint32_t program[56]={' + ','.join(f'{v}u' for v in code) + '};\n'
        f"static const unsigned family={winner['kind']},left={left},right={right},"
        f"flip={winner['flip']};\nstatic const uint64_t threshold={winner['cut']}ull;\n")
    metrics, _ = invoke(['cc', '-O3', '-DGB_FROZEN', '-I', kit, '-I', ROOT / 'runtime',
                         '-c', HERE / 'probe.c', '-o', lib / 'order.o'], b'', work)
    return kit, dict(header=digest(header), compile=metrics)


def verify(app, stdin, expected, work):
    metrics, stdout = invoke([app], stdin, work)
    if stdout != expected:
        raise ValueError(f'{app.name} produced unexpected output')
    return metrics


def compare(freeze, work):
    frozen = json.loads(freeze.read_bytes())
    check_source(frozen)
    fingerprint = digest(freeze)
    seed = int(fingerprint[:16], 16)
    clients = generate(seed)
    if len(clients) != 2:
        raise ValueError('Expected one client per task')
    rng = Random(seed)
    result = dict(freeze=fingerprint, seed=seed, client=digest(HERE / 'client.py'),
                  platform=platform.platform(), nice=os.nice(0), rounds=ROUNDS,
                  compiler=subprocess.check_output(['cc', '--version'], text=True).splitlines()[0],
                  driver=digest(RELEASE / 'goodboy'), frontend=digest(RELEASE / 'goodboy-cc'),
                  programs={})
    for task, (name, source, stdin, expected, count) in enumerate(clients):
        policies = frozen['results'][str(task)]['policies']
        if set(policies) != set(LABELS[1:]):
            raise ValueError('Unexpected frozen candidates')
        src = work / (name + '.boy')
        src.write_text(source)
        emitted = subprocess.check_output([RELEASE / 'goodboy', 'emit', src])
        # UINT32_MAX + 1 exceeds the proven-histogram budget. The ordinary
        # rank macro must delegate to rc_order with RC_ORDER_AUTO.
        if emitted.count(b'RC_PROVEN_RANK_WITH(') != 1 or b'4294967296ULL' not in emitted:
            raise ValueError('Expected an unbounded rank producer')
        row = result['programs'][name] = dict(
            task=task, actions=ACTIONS[task], source=digest(src), queries=count,
            emitted=sha256(emitted).hexdigest(), stdin=sha256(stdin).hexdigest(),
            expected=sha256(expected).hexdigest(), variants={}, order=[])
        order = list(LABELS)
        rng.shuffle(order)
        row['build_order'] = order.copy()
        apps = {}
        for label in order:
            kit, extra = RELEASE, {}
            if label != 'release':
                kit, extra = setup(work, task, label, policies[label]['winner'])
            obj = kit / 'lib/order.o'
            app = apps[label] = work / f'{name}-{label}'
            build, _ = invoke([kit / 'goodboy', 'release', app, src], b'', work)
            if subprocess.check_output([kit / 'goodboy', 'emit', src]) != emitted:
                raise ValueError('Generated C changed between kits')
            row['variants'][label] = dict(
                build=build, bytes=app.stat().st_size, binary=digest(app), runs=[],
                object=dict(bytes=obj.stat().st_size, digest=digest(obj), **extra))
        for label in order:
            row['variants'][label]['warmup'] = verify(apps[label], stdin, expected, work)
        # Mirror each randomized order to balance early and late positions.
        for turn in range(ROUNDS):
            if turn % 2:
                order.reverse()
            else:
                rng.shuffle(order)
            row['order'].append(order.copy())
            for label in order:
                run = verify(apps[label], stdin, expected, work)
                row['variants'][label]['runs'].append(run)
    if digest(freeze) != fingerprint or digest(HERE / 'client.py') != result['client']:
        raise RuntimeError('Inputs changed during the experiment')
    check_source(frozen)
    return result


def report(data):
    print(f"System {data['platform']}  nice {data['nice']}  seed {data['seed']}")
    print(f"Freeze {data['freeze']}  client {data['client']}")
    print('Each process checked against Python. One unscored warmup per binary.')
    print('Per-process medians. Paired ratios are release / variant. Build uses the stock release driver.')
    print('Object CPU covers offline selector compilation separately. The release object was prebuilt.')
    totals = {label: [] for label in LABELS}
    for name, row in data['programs'].items():
        stats = row['variants']
        base = stats['release']['runs']
        print(f"task {row['task']}  {name}  {row['queries']} requests/process  {len(base)} rounds")
        print('policy   cpu_us  wall_us  rss_KiB exe_bytes buildCPU_us buildWall_us buildRSS_KiB '
              'obj_bytes objCPU_us CPU_ratio wall_ratio CPU_wins')
        for label in LABELS:
            s = stats[label]
            runs, build, obj = s['runs'], s['build'], s['object']
            cpu = median(x['cpu_us'] for x in runs)
            wall = median(x['wall_ns'] for x in runs) / 1000
            rss = median(x['rss_bytes'] for x in runs) / 1024
            ratios = [x['cpu_us']/y['cpu_us'] for x, y in zip(base, runs, strict=True)]
            walls = [x['wall_ns']/y['wall_ns'] for x, y in zip(base, runs, strict=True)]
            totals[label].append(median(ratios))
            setup_us = str(obj['compile']['cpu_us']) if 'compile' in obj else '-'
            print(f"{label:8} {cpu:6.0f} {wall:8.0f} {rss:8.0f} {s['bytes']:9d} "
                  f"{build['cpu_us']:11d} {build['wall_ns']/1000:12.0f} {build['rss_bytes']/1024:12.0f} "
                  f"{obj['bytes']:9d} {setup_us:>9} {median(ratios):9.3f} {median(walls):10.3f} "
                  f"{sum(x > 1 for x in ratios):5d}/{len(runs)}")
    print('Equal-weight geometric mean of the paired median CPU ratios')
    print('  '.join(f'{k} {geometric_mean(v):.3f}x' for k, v in totals.items()))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--frozen', type=Path, default=ROOT / 'evidence/v42/raw-freeze.json')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--out', type=Path)
    mode.add_argument('--read', type=Path)
    args = parser.parse_args()
    if args.read:
        report(json.loads(args.read.read_bytes()))
    else:
        with TemporaryDirectory(prefix='gb-raw-app-') as folder:
            record = compare(args.frozen, Path(folder))
        args.out.write_text(json.dumps(record, indent=1) + '\n')
        report(record)
