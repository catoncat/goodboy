"""Differential check for three Goodboy programs against the upstream oracle."""
import argparse
from pathlib import Path
import random
import runpy
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
JOBS = ('parse', 'csv', 'markdown')


def questions(oracle, changed):
    rng = random.Random(8352 + int(changed))
    for name in JOBS:
        for n in (1, 2, 3, 4, 5, 7, 13, 19, 64, 128, 135, 311, 401, 509, 701, 977, 1280, 2000):
            for _ in range(2):
                query = f'{name} {rng.getrandbits(32)} {n}'
                if name == 'parse':
                    query += f' {rng.randrange(1, 7)}'
                yield query
    if changed:
        yield from (q for q in oracle['CHANGE_QUESTIONS'] if q.split()[0] in JOBS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fighter', nargs='?', type=Path, default=ROOT/'fighters/goodboy')
    parser.add_argument('--compiler', type=Path, default=ROOT/'build/goodboy')
    parser.add_argument('--upstream', type=Path, default=ROOT/'build/repos/leaderboards')
    args = parser.parse_args()
    oracle = runpy.run_path(str(args.upstream/'engine/oracle.py'))
    with TemporaryDirectory() as tmp:
        program = Path(tmp)/'runner'
        for changed in (False, True):
            folder = 'changes' if changed else 'jobs'
            sources = [args.fighter/'jobs/aux.boy',
                       *(args.fighter/folder/(j+'.boy') for j in JOBS)]
            queries = list(questions(oracle, changed))
            answer = oracle['changed' if changed else 'answer']
            expected = list(map(answer, queries))
            for mode in ('build', 'release'):
                subprocess.run([args.compiler, mode, program, *sources], check=True)
                got = subprocess.check_output([program], input='\n'.join(queries)+'\n',
                                              text=True).splitlines()
                for q, correct, actual in zip(queries, expected, got, strict=True):
                    if correct != actual:
                        raise ValueError((q, correct, actual))
                print(folder, mode, len(queries), 'passed')


if __name__ == '__main__':
    main()
