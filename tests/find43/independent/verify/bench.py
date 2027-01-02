"""End-to-end Goodboy release comparison. No automatic fallback to stripped sources."""
import argparse
import itertools
import json
import os
from pathlib import Path
import random
import re
from statistics import median
import subprocess
import time

ROOT = Path(__file__).resolve().parent
MASK = (1 << 32) - 1
BASE = 16777619
TARGET = 16_000_000
SAMPLES = 5


def water(v, m):
    # Marginal price increases, expressed as excess above each threshold.
    return (85*m + 7*v + 4*max(v-128, 0) + 8*max(v-256, 0)) & MASK


def transit(t):
    fares = [180]*6 + [240] + [320]*3 + [240]*6 + [320]*3 + [240]*3 + [180]*2
    return fares[(t // 60) % 24]


def color(r, g, b):
    if max(r, g, b) >= 16:
        return 0xff00ff
    return 17 * (65536*r + 256*g + b)


APPS = [(water, (256, 16)), (transit, (1440,)), (color, (16, 16, 16))]


def workload(oracle, dims):
    rng = random.Random(7301 + len(dims))
    rows = list(itertools.product(*map(range, dims)))
    inside = len(rows)
    for axis, size in enumerate(dims):
        for edge in (size, size+1, 1 << 31, MASK):
            for row in ([0]*len(dims), [d-1 for d in dims]):
                row[axis] = edge
                rows.append(tuple(row))
    rows.append((MASK,)*len(dims))
    for _ in range(inside // 64):
        rows.append(tuple(rng.randrange(d, MASK+1) for d in dims))
    rows = list(dict.fromkeys(rows))
    rng.shuffle(rows)
    data = ('%d\n' % len(rows) + ''.join(' '.join(map(str, row))+'\n' for row in rows)).encode()
    answers = [oracle(*row) for row in rows]
    rounds = (TARGET + len(rows) - 1) // len(rows)
    # One traversal maps h -> scale*h + offset modulo 2**32.
    offset = 0
    for value in answers:
        offset = (offset * BASE + value) & MASK
    scale = pow(BASE, len(rows), MASK+1)
    digest = 0
    for _ in range(rounds):
        digest = (digest * scale + offset) & MASK
    return rows, inside, data, answers, rounds, digest


def run(cmd, directory, data=b''):
    start = time.perf_counter_ns()
    result = subprocess.run(cmd, cwd=directory, input=data, stdout=subprocess.PIPE,
                            check=True, timeout=30)
    return result.stdout, (time.perf_counter_ns()-start) / 1e6


def benchmark(gb, directory, snapshot, oracle, dims, reverse):
    name = oracle.__name__
    src = ROOT / (name + '.boy')
    modes = [('source', ['--discovery=source']), ('discovery', [])]
    if snapshot:
        plain, count = re.subn(r'(?m)^discover (fn .*?) over \([^)]+\) \{',
                               r'\1 {', src.read_text())
        if count != 1:
            raise ValueError(f'{src}: expected exactly one annotation')
        src = directory / src.name
        src.write_text(plain)
        modes = [('stripped', [])]
    elif reverse:
        modes.reverse()
    rows, inside, data, answers, rounds, digest = workload(oracle, dims)
    result = dict(app=name, domain=dims, inside=inside, outside=len(rows)-inside,
                  rounds=rounds, calls=rounds*len(rows), digest=digest, modes={})
    programs = []
    for mode, flags in modes:
        exe = directory / (name + '-' + mode)
        _, ms = run([gb, 'release', exe, *flags, src], directory)
        stats = dict(compile_ms=ms, executable_bytes=exe.stat().st_size, samples_ms=[])
        result['modes'][mode] = stats
        raw, _ = run([exe, '0'], directory, data)
        lines = raw.splitlines()
        if len(lines) != len(rows):
            raise ValueError(f'{exe}: expected {len(rows)} answers, got {len(lines)}')
        for row, want, got in zip(rows, answers, lines):
            if got != str(want).encode():
                raise ValueError(f'{exe} {row}: expected {want}, got {got!r}')
        programs.append((exe, stats))
    for trial in range(SAMPLES+1):
        for exe, stats in (programs if trial % 2 == 0 else reversed(programs)):
            raw, ms = run([exe, str(rounds)], directory, data)
            if raw != f'{digest}\n'.encode():
                raise ValueError(f'{exe}: expected digest {digest}, got {raw!r}')
            if trial:
                stats['samples_ms'].append(ms)
    for stats in result['modes'].values():
        stats['median_ms'] = median(stats['samples_ms'])
    if not snapshot:
        ref = result['modes']['source']
        opt = result['modes']['discovery']
        result.update(speedup=ref['median_ms']/opt['median_ms'],
                      extra_compile_ms=opt['compile_ms']-ref['compile_ms'],
                      extra_bytes=opt['executable_bytes']-ref['executable_bytes'])
    print(json.dumps(result), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('goodboy', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--snapshot', action='store_true',
                        help='smoke test only, strip annotations on an older compiler')
    args = parser.parse_args()
    if not args.goodboy.is_absolute() or not args.goodboy.is_file() or not os.access(args.goodboy, os.X_OK):
        parser.error('goodboy must be an absolute path to an executable')
    if args.out.exists() or args.out.is_symlink():
        parser.error('output directory must be new')
    os.nice(max(0, 15 - os.getpriority(os.PRIO_PROCESS, 0)))
    out = args.out.resolve()
    out.mkdir(parents=True)
    os.environ['TMPDIR'] = str(out)
    results = [benchmark(args.goodboy, out, args.snapshot, fn, dims, i % 2)
               for i, (fn, dims) in enumerate(APPS)]
    (out/'results.json').write_text(json.dumps(results, indent=2)+'\n')


if __name__ == '__main__':
    main()
