"""Build two private variants of the full program and time only their real sort jobs.

Use in the Linux ARM64 builder. Args: path to a Goodboy kit, unmodified
CompilerBench clock executable, public numbers.json, output file.
"""
import argparse
import json
from pathlib import Path
from statistics import geometric_mean, median
from subprocess import run
from tempfile import TemporaryDirectory
from duel import measure

root = Path(__file__).resolve().parents[1]
source = root/'fighters/goodboy'
parser = argparse.ArgumentParser(description=__doc__)
for p in ('kit','clock','numbers','output'):
    parser.add_argument(p,type=Path)
args=parser.parse_args()
timings={}
with TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    kit=args.kit.resolve()
    for mode in ('build','release'):
        run([kit/'goodboy',mode,tmp/'rank',root/'tests/rank.boy'],check=True)
        run(['python3',root/'tests/rank_test.py',tmp/'rank'],check=True)
    samples=json.loads(args.numbers.read_text())['answers']['sort']
    for rev in (False, True):
        key = 'reverse' if rev else 'stable'
        jobs=sorted((source/'jobs').glob('*.boy'))
        idx=next(i for i,p in enumerate(jobs) if p.stem=='sort')
        if rev: jobs[idx]=source/'changes/sort.boy'
        original=jobs[idx].read_text()
        direct = (
            'vec U keys(n); vec U ids(n);\n'
            '    each i in n { keys[i] = roll(&seed) >> 20; }\n'
            f'    rc_order(keys, n, ids, {int(rev)}, RC_ORDER_AUTO);\n    '
        )
        modified=original[:original.index('rank keys')]+direct+original[original.index('U total'):]
        (tmp/'base.boy').write_text(modified)
        run([kit/'goodboy','release',tmp/'rank',*jobs],check=True)
        jobs[idx]=tmp/'base.boy'
        run([kit/'goodboy','release',tmp/'base',*jobs],check=True)
        queries=[f'sort {2774813107+7919*i} 100000' for i in range(24)]
        def answers(name):
            return run([tmp/name],input='\n'.join(queries)+'\n',text=True,capture_output=True,
                       check=True).stdout.splitlines()
        expected=answers('base')
        assert (rev or expected==samples) and expected==answers('rank')
        trials = timings[key] = {'base':[], 'rank':[]}
        for r in range(9):
            for name in (['base','rank'] if r%2 else ['rank','base']):
                trials[name].append(measure(args.clock.resolve(),tmp,tmp/name,queries,expected,.125)['ns'])
        ratio=geometric_mean(b/c for b,c in zip(*trials.values()))
        print(key,'baseline %.2f us  rank %.2f us  paired %.4fx  implied Peak %.4fx' %
              (median(trials['base'])/1000,median(trials['rank'])/1000,ratio,ratio**(1/20)))
args.output.write_text(json.dumps(timings,indent=2)+'\n')
