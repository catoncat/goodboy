"""Exercise checked collection clients, persistent lookups, and five arena jobs."""
import argparse
import json
from pathlib import Path
import random
import runpy
import subprocess
import tempfile
from api_data import exercise

ROOT = Path(__file__).resolve().parents[1]
FIGHTER = ROOT/'fighters/goodboy'
CHANGES = ('words', 'lru', 'shapes')
JOBS = CHANGES + ('snapshots', 'route')

def persistent(seed, n):
    """Independent immutable tree. Insert by copying only the search path."""
    def draw():
        nonlocal seed
        seed = (1664525 * seed + 1013904223) & 0xffffffff
        return seed

    def insert(tree, x):
        if tree is None:
            return x, None, None
        key, left, right = tree
        if x < key:
            return key, insert(left, x), right
        if x > key:
            return key, left, insert(right, x)
        return tree

    root, versions = None, []
    for _ in range(n):
        root = insert(root, draw() >> 12)
        versions.append(root)
    total = 0
    for _ in range(n):
        node, x = versions[draw() % n], draw() >> 12
        while node:
            key, left, right = node
            if x == key:
                break
            node = left if x < key else right
        total = (31 * total + key) & 0xffffffff
    return f'{total:08x}'


def answers(changed, upstream):
    jobs, rows = CHANGES if changed else JOBS, {}
    for line in (ROOT/'tests'/('changes.txt' if changed else 'tiny.txt')).read_text().splitlines():
        q, a = line.rsplit(' ', 1)
        if q.split()[0] in jobs:
            rows[q] = a
    rng = random.Random(0xA3F2C8)
    if not changed:
        saved = json.loads((ROOT/'evidence/v3/v7.json').read_text())['answers']
        sizes = dict(line.split(' ', 1) for line in (ROOT/'tests/sizes.txt').read_text().splitlines())
        for job in jobs:
            for i, a in enumerate(saved[job]):
                rows[f'{job} {2774813107 + i*7919} {sizes[job]}'] = a
        # Include an absent query for zero, repeated keys and partial batches.
        for seed in (0, 1869465083, 2110910666, 4294967295, rng.getrandbits(32)):
            for n in (0, 1, 2, 3, 4, 5, 7, 9, 129, 1041, 4099):
                rows[f'snapshots {seed} {n}'] = persistent(seed, n)
    if upstream:
        ref = runpy.run_path(str(upstream/'engine/oracle.py'))['changed' if changed else 'answer']
        for job in jobs:
            for n in (1, 2, 3, 7, 8, 9, 17, 255, 346, 512, 777, 1217, 3231):
                args = f'{1 + n % 147} {n}' if job == 'lru' else str(n)
                q = f'{job} {rng.getrandbits(32)} {args}'
                rows[q] = ref(q)
        for q in ('words 21 0', 'shapes 4294967295 0', 'lru 1 1 2782'):
            rows[q] = ref(q)
    return rows


def verify(cc, tmp, upstream):
    app = tmp/'jobs'
    for changed in (False, True):
        jobs = CHANGES if changed else JOBS
        rows = answers(changed, upstream)
        sources = [FIGHTER/'jobs/aux.boy']
        sources.extend(FIGHTER/('changes' if changed else 'jobs')/(j+'.boy') for j in jobs)
        subprocess.run([cc, 'check', *sources], check=True, timeout=30)
        for mode in ('build', 'release'):
            subprocess.run([cc, mode, app, *sources], check=True, timeout=60)
            out = subprocess.check_output([app], input='\n'.join(rows)+'\n', text=True, timeout=60)
            for q, got in zip(rows, out.splitlines(), strict=True):
                if got != rows[q]:
                    raise AssertionError((q, rows[q], got))
            print(f'{mode}: {len(rows)} {"changed" if changed else "ordinary"} data answers matched')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler', type=Path, nargs='?', default=ROOT/'build/goodboy')
    parser.add_argument('--arena', '--upstream', type=Path)
    parser.add_argument('--api-only', action='store_true', help='test collections without fighter sources')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='goodboy-data-') as directory:
        exercise(args.compiler.resolve(), Path(directory))
        if not args.api_only:
            verify(args.compiler.resolve(), Path(directory), args.arena)
