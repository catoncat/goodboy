"""Checked text primitives, arena clients and optional allocation experiment."""
import argparse
import json
import os
from pathlib import Path
import random
import resource
import runpy
import statistics
import subprocess
import tempfile
from api_text import exercise

ROOT = Path(__file__).resolve().parents[1]
FIGHTER = ROOT / 'fighters/goodboy'
CHANGES = ('parse', 'vm', 'markdown')
JOBS = CHANGES + ('json', 'regex')

def answers(changed, upstream):
    jobs = CHANGES if changed else JOBS
    rows = {}
    path = ROOT/'tests'/('changes.txt' if changed else 'tiny.txt')
    for line in path.read_text().splitlines():
        question, expected = line.rsplit(' ', 1)
        if question.split()[0] in jobs:
            rows[question] = expected
    if not changed:
        saved = json.loads((ROOT/'evidence/v3/v7.json').read_text())['answers']
        sizes = dict(line.split(' ', 1) for line in (ROOT/'tests/sizes.txt').read_text().splitlines())
        for job in jobs:
            for i, expected in enumerate(saved[job]):
                rows[f'{job} {2774813107 + i*7919} {sizes[job]}'] = expected
    if upstream:
        reference = runpy.run_path(str(upstream/'engine/oracle.py'))['changed' if changed else 'answer']
        rng = random.Random(0x67ec41)
        for job in jobs:
            for n in (0, 1, 2, 7, 19, 124, 321):
                for seed in (0, 4294967295, rng.getrandbits(32)):
                    args = f'{max(1, n)} {n % 8}' if job == 'parse' else str(n)
                    question = f'{job} {seed} {args}'
                    rows[question] = reference(question)
    return rows


def verify(cc, tmp, upstream):
    app = tmp/'jobs'
    for changed in (False, True):
        jobs = CHANGES if changed else JOBS
        src = [FIGHTER/'jobs/aux.boy']
        src.extend(FIGHTER/('changes' if changed else 'jobs')/(job+'.boy') for job in jobs)
        rows = answers(changed, upstream)
        subprocess.run([cc, 'check', *src], check=True, timeout=30,
                       env={**os.environ, 'CC': str(tmp/'absent-c-compiler')})
        for mode in ('build', 'release'):
            subprocess.run([cc, mode, app, *src], check=True, timeout=60)
            result = subprocess.check_output([app], input='\n'.join(rows)+'\n', text=True, timeout=60)
            for question, got in zip(rows, result.splitlines(), strict=True):
                if got != rows[question]:
                    raise AssertionError((question, rows[question], got))
            print(f'{mode}: {len(rows)} {"changed" if changed else "ordinary"} text answers matched')


def study(cc, tmp):
    """Ablate only word placement. Use the same programs and seeds in both arms."""
    src = FIGHTER/'jobs'
    alt = []
    for job in ('regex', 'json'):
        name = job+'.boy'
        code = (src/name).read_text()
        code = code.replace('spell(r, b);', 'append_text(b, word(r));')
        code = code.replace('    let words = buffer(n * 18u);\n', '').replace('word_into(r, words)', 'word(r)')
        if code == (src/name).read_text() or 'word_into(' in code:
            raise AssertionError(f'update study substitution for {job}')
        (tmp/name).write_text(code)
        alt.append(tmp/name)
    binaries = [tmp/'per-word', tmp/'shared']
    for app, files in zip(binaries, [alt, [src/path.name for path in alt]], strict=True):
        subprocess.run([cc, 'release', app, src/'aux.boy', *files], check=True, timeout=60)

    def child_cpu():
        r = resource.getrusage(resource.RUSAGE_CHILDREN)
        return r.ru_utime + r.ru_stime

    rng = random.Random(5815397)
    for job, n in [('regex', 20000), ('json', 5000)]:
        data = ''.join(f'{job} {rng.getrandbits(32)} {n}\n' for _ in range(18)).encode()
        expected, times = None, {app: [] for app in binaries}
        for lap in range(9):
            for app in binaries[::1 if lap % 2 else -1]:
                begin = child_cpu()
                out = subprocess.check_output([app], input=data, timeout=30)
                duration = (child_cpu() - begin) * 1000 / 18
                if expected is None:
                    expected = out
                if out != expected:
                    raise AssertionError('different results in ablation')
                if lap:
                    times[app].append(duration)
        print(job, 'median child CPU ms/request', {p.name: round(statistics.median(t), 4)
                                                   for p, t in times.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler', type=Path, nargs='?', default=ROOT/'build/goodboy')
    parser.add_argument('--api-only', action='store_true', help='test the standard library without fighter sources')
    parser.add_argument('--arena', type=Path, help='CompilerBench checkout with engine/oracle.py')
    parser.add_argument('--study', action='store_true', help='compare per-word and shared buffers')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='goodboy-text-') as folder:
        cc, tmp = args.compiler.resolve(), Path(folder)
        exercise(cc, tmp)
        if not args.api_only:
            verify(cc, tmp, args.arena)
        if args.study:
            study(cc, tmp)
