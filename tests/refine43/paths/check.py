"""Post-exam exact path replay. From repo root: python3 -B tests/refine43/paths/check.py"""
import csv
import os
from collections import Counter
from pathlib import Path
import subprocess
import tempfile

from independent import cold

HERE = Path(__file__).resolve().parent
T = Path('tools/refine43')
SEALED = Path('tests/refine43/sealed')
TRIALS = Path('evidence/refine43/sealed/trials.tsv')
FIELDS = ('estimate', 'checks', 'expanded', 'step', 'budget')
FAMILIES = {'sealed1': 22, 'sealed2': 20, 'sealed3': 22}
ORDER = (20, *range(20), *range(21, 26))


def archive():
    groups = {}
    with TRIALS.open(encoding='ascii', newline='') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            key = (r['family'], int(r['index']), r['view'])
            meta = (r['mask'], int(r['time']), int(r['score']))
            expected, bills = groups.setdefault(key, (meta, {}))
            k = int(r['method'])
            assert meta == expected and k in ORDER and k not in bills, (key, k)
            # No failures in this archive. Never compare a retried bill to a raw cost.
            assert r['retry'] == '0', (key, k, 'retry requires separate accounting')
            bills[k] = tuple(int(r[field]) for field in FIELDS)
    expected = {(family, i, view) for family, size in FAMILIES.items()
                for i in range(size) for view in ('original', 'corner')}
    assert groups.keys() == expected and all(len(bills) == len(ORDER) for _, bills in groups.values())
    return groups


def compile_driver(tmp, model):
    app = tmp / model.parent.name
    shape = tmp / 'shape.boy'
    library = tmp / 'library.boy'
    with shape.open('wb') as out:
        subprocess.run(['build/goodboy-cc', '--experience-shape', 'build/action.boy', model],
                       stdout=out, check=True, timeout=30)
    with library.open('wb') as out:
        subprocess.run(['awk', '-f', T/'adapter.awk', 'build/action.boy'],
                       stdout=out, check=True, timeout=30)
    subprocess.run(['build/goodboy', 'release', app, library, 'build/experience.boy', shape,
                    T/'probe.boy', T/'decide.boy', HERE/'paths.boy', model], check=True,
                   timeout=90, env=dict(os.environ, TMPDIR=str(tmp)))
    return app


def verify(app, judge, case, key, original, group):
    (mask, t, score), bills = group
    assert set(mask) <= {'0', '1'} and '1' in mask and len(mask) == len(original[0])
    raw = subprocess.run([app, *case], input=f'{mask}\n{t}\n', text=True,
                         stdout=subprocess.PIPE, timeout=45, check=True).stdout.splitlines()
    assert len(raw) == 1 + len(ORDER), key
    worlds, actions, deadline = map(int, raw[0].split())
    assert original[:2] == ('1'*actions, deadline) and 0 <= t <= deadline, key
    n, q, words = cold(key[0], case, mask, t, judge)
    assert (n, q) == (worlds, score), (key, 'independent result', n, q, worlds, score)
    for k, line in zip(ORDER, raw[1:]):
        method, *metrics, trace = line.split(' ')
        assert int(method) == k and tuple(map(int, metrics)) == bills[k], (key, k, 'bill')
        if score == 65:
            assert trace == '!', (key, k, trace)
            continue
        worst, *paths = trace.split('|')
        assert int(worst) == score and len(paths) == worlds, (key, k, 'score', trace)
        for w, (path, expected) in enumerate(zip(paths, words)):
            actual = tuple(ord(c)-33 for c in path)
            assert actual == expected, (key, k, 'world', w, actual, expected)
    return words


def run():
    data, total = archive(), Counter()
    with tempfile.TemporaryDirectory(prefix='gb-paths-') as temp:
        for family, size in FAMILIES.items():
            folder = SEALED / family
            cases = (folder/'cases.tsv').read_text(encoding='ascii').splitlines()
            assert len(cases) == size
            app = compile_driver(Path(temp).resolve(), folder/'model.boy')
            count = Counter()
            for i, row in enumerate(cases):
                original = data[family, i, 'original'][0]
                for view in ('original', 'corner'):
                    key = (family, i, view)
                    edited = data[key][0]
                    assert edited[2] == original[2], key
                    if view == 'corner' and (original[2] == 65 or original[:2] == edited[:2]):
                        continue
                    words = verify(app, folder/'judge.py', row.split('\t'), key, original, data[key])
                    if view == 'original':
                        baseline = words
                    else:
                        assert words == baseline, (key, 'corner changed the canonical policy')
                    count[view] += 1
                    count['impossible'] += int(edited[2] == 65)
                    count['paths'] += len(words)
                    count['actions'] += sum(map(len, words))
            total.update(count)
            report(family, count)
    assert (total['original'], total['corner']) == (64, 39)
    report('all', total)


def report(name, count):
    cases = count['original'] + count['corner']
    print(name, 'originals', count['original'], 'infeasible', count['impossible'],
          'distinct_feasible_corners', count['corner'], 'cold', cases,
          'candidate_solves', 25*cases, 'candidate_world_paths', 25*count['paths'],
          'candidate_action_ids', 25*count['actions'], 'bills_including_cold', 26*cases,
          flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('This check requires assertions. Run Python without -O.')
    run()
