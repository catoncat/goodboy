"""Run the text programs on fresh inputs against the upstream Python oracle."""
import argparse
from pathlib import Path
from random import Random
import runpy
from subprocess import run
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def questions(rng, changed, upstream):
    for n in (1, 2, 3, 4, 5, 7, 17, 63, 127, 257, 607, 867, 1201, 2513):
        for seed in (rng.getrandbits(32), rng.getrandbits(32)):
            yield f'parse {seed} {n} {rng.randrange(0, 9)}'
            yield f'markdown {seed} {n}'
            if not changed:
                yield f'json {seed} {n}'
    if changed:
        yield from (q for q in upstream['CHANGE_QUESTIONS'] if q.startswith(('parse ', 'markdown ')))
    else:
        yield 'json 0 0'
        for sizes in ('parse {} 4000 40', 'json {} 5000', 'markdown {} 3000'):
            yield sizes.format(rng.getrandbits(32))


def verify(args, tmp):
    upstream = runpy.run_path(str(args.upstream/'engine/oracle.py'))
    rng = Random(args.seed)
    for changed in (False, True):
        side = 'changes' if changed else 'jobs'
        jobs = ('parse', 'markdown') if changed else ('parse', 'markdown', 'json')
        src = [args.fighter/'jobs/aux.boy', *(args.fighter/side/(job+'.boy') for job in jobs)]
        lines = list(questions(rng, changed, upstream))
        expected = list(map(upstream['changed' if changed else 'answer'], lines))
        for mode in ('build', 'release'):
            app = tmp/'app'
            run([args.compiler, mode, app, *src], check=True, timeout=60)
            output = run([app], input='\n'.join(lines)+'\n', capture_output=True,
                         text=True, check=True, timeout=30)
            for query, want, got in zip(lines, expected, output.stdout.splitlines(), strict=True):
                if want != got:
                    raise AssertionError((query, want, got))
            if output.stderr:
                raise AssertionError(output.stderr)
            print(f'{side} {mode}: {len(lines)} oracle answers passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, default=ROOT/'build/goodboy')
    parser.add_argument('--fighter', type=Path, default=ROOT/'fighters/goodboy')
    parser.add_argument('--upstream', type=Path, default=ROOT/'build/repos/leaderboards')
    parser.add_argument('--seed', type=int, default=878631)
    with TemporaryDirectory() as tmp:
        verify(parser.parse_args(), Path(tmp))
