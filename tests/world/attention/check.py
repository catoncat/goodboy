"""Run from the repository root. All generated files live in one temporary directory."""
import argparse
from collections import defaultdict
import csv
import io
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(1, str(ROOT / 'tests/world'))
from audit import FIELDS, METHODS, ask, examples
from replay import EXTRA, PEOPLE, SUMMARY, digest, life_records, observe, reveal, summaries

PRIMARY = METHODS + ('shuffled',)
PAIRED = ('frozen', 'short', 'local', 'local_likely')
SMOKE = (9211, 9215)


def build(name, *sources):
    subprocess.run([ROOT / 'build/goodboy', 'release', Path.cwd() / name, *sources], check=True)


def canonical(data):
    return json.dumps(data, sort_keys=True, indent=2) + '\n'


def table(rows, *, sep=',', end='\n'):
    buf = io.StringIO()
    csv.writer(buf, delimiter=sep, lineterminator=end).writerows(rows)
    return buf.getvalue()


def records(fields, rows, tsv=False):
    # The archived choices and outcomes used the CSV writer's CRLF default.
    return table([fields, *([r[k] for k in fields] for r in rows)],
                 sep='\t' if tsv else ',', end='\n' if tsv else '\r\n')


def compare(name, text, expected):
    got = digest(text)
    if got != expected:
        raise AssertionError(f'{name} SHA-256 {got}, expected {expected}')
    return got


def seals():
    # Reconstitute the two original manifests, including historical build hashes.
    archive = defaultdict(dict)
    with (HERE / 'seals.tsv').open() as f:
        for r in csv.DictReader(f, delimiter='\t'):
            record = archive[r['record']]
            assert r['artifact'] not in record
            record[r['artifact']] = r['sha256']
    for stage in ('trial', 'paired'):
        compare(stage, canonical(archive[stage]), archive['reference'][stage + '/seal'])
    return archive


def freeze(stage, choices, artifacts, seal):
    # Match native evidence and read back the exact choices before any test future.
    path = Path(stage + '.in')
    path.write_bytes(records(FIELDS, choices).encode())
    data = path.read_bytes().decode()
    if seal is not None:
        prefix = 'sealed/' if stage == 'trial' else ''
        for name, text in artifacts.items():
            compare(name, text, seal[prefix + name])
        sha = compare(stage + ' choices', data, seal[prefix + 'choices.csv'])
        print(f'{stage}  {len(choices)} choices sealed  {sha}', file=sys.stderr, flush=True)
    return list(csv.DictReader(io.StringIO(data)))


def case(label, args, alphabet, rng, skip=False):
    # Even the two-case smoke uses the trial's original tie orders.
    ids, order = list(PEOPLE), alphabet[1:]
    rng.shuffle(ids)
    rng.shuffle(order)
    salt = rng.randrange(1, 2**32)
    if skip:
        return None
    rows, fingerprint = observe(args)
    return dict(condition=label, args=args, actors=ids, order=order, salt=salt,
                prefix=fingerprint, rows=[rows[i] for i in ids])


def primary(full, archive):
    train = []
    for seed in range(8101, 8106):
        rows, _ = observe([seed, 1, 40, 2, 1, 48], check=full)
        if seed == 8101:
            reference = rows
        train.extend(rows)
    assert len(train) == 200 and sum(len(s) - 3 for s in train) == 9000
    rng = random.Random(61137)
    rng.shuffle(train)
    words = sorted({x for s in train for x in s} - {'-'})
    rng.shuffle(words)
    alphabet = ['-', *words]
    cases = []
    for label, start in [('ordinary', 9201), ('shifted', 9301), ('stress', 9401)]:
        for i in range(18):
            args = [start+i, int(label != 'shifted'), 5*(i%8) if label == 'stress' else 40,
                    2 if label == 'ordinary' else (1, 3, 4)[i%3], int(label != 'stress'), 18+i]
            c = case(label, args, alphabet, rng, skip=not full and args[0] not in SMOKE)
            if c:
                cases.append(c)

    choices, data, output = ask(train, alphabet, cases)
    renamed = ['-', *reversed(words)]
    assert ask(train, renamed, cases)[0] == choices
    scrambled = [s.copy() for s in train]
    shuffle = random.Random(4941)
    for s in scrambled:
        shuffle.shuffle(s)
    controls, other, replies = ask(scrambled, alphabet, cases)
    choices.extend(dict(r, method='shuffled') for r in controls if r['method'] == 'lift')
    assert len(choices) == (324 if full else 12)
    if full:
        assert sum(r['questions'] for r in choices if r['method'] == 'lift') == 6733
    mapping = [{k: v for k, v in c.items() if k != 'rows'} for c in cases]
    artifacts = {'observations.txt': data, 'decisions.txt': output,
                 'mapping.json': canonical(dict(alphabet=alphabet, cases=mapping)),
                 'shuffled_training.txt': '\n'.join(other.splitlines()[2:2+len(train)]) + '\n',
                 'shuffled_decisions.txt': replies}
    picks = freeze('trial', choices, artifacts, archive['trial'] if full else None)
    return cases, picks, (alphabet, train, reference)


def diagnostic(alphabet, train, reference, archive):
    cases, choices, logs = [], [], []
    for i in range(12):
        for credit in (1, 0):
            rng = random.Random(1711 + i)
            args = [9601+i, credit, 40, 2, 1, 20+i]
            c = case('on' if credit else 'off', args, alphabet, rng)
            cases.append(c)
            short = [s[:args[-1]-1] for s in reference]
            # Undo the query permutation before the independent training shuffle.
            local = [s[:-1] for _, s in sorted(zip(c['actors'], c['rows']))]
            rng.shuffle(short)
            rng.shuffle(local)
            assert len(short) == len(local) == 40
            assert all(len(s) == args[-1] - 1 for s in short + local)
            runs = []
            for name, source in [('frozen', train), ('short', short), ('local', local)]:
                result, packet, output = ask(source, alphabet, [c])
                runs.append(dict(input_sha256=digest(packet), output=output))
                for r in result:
                    if r['method'] == 'lift':
                        choices.append(dict(r, method=name))
                    elif name == 'local' and r['method'] == 'likely':
                        choices.append(dict(r, method='local_likely'))
            logs.append(dict(args=args, prefix=c['prefix'], runs=runs))
    assert len(choices) == 96
    return cases, freeze('paired', choices, {'native.json': canonical(logs)}, archive['paired'])


def witnesses(results):
    pair = [r for r in results if r['method'] == 'lift' and int(r['seed']) in SMOKE]
    assert [(r['actor'], r['normal'], r['delayed'], r['class']) for r in pair] == [
        ('4', 'Repay', 'Crew', 'hit'), ('26', '-', '-', 'neither')]
    for r in pair:
        assert (r['older'], r['previous'], r['cue'], r['target']) == ('-', '-', 'Crew', 'Repay')
        assert (r['prior_ppm'], r['updated_ppm']) == ('31943', '805110')


def run(full, show):
    build('notice', HERE / 'notice.boy')
    examples()
    rules = ROOT / 'examples/delta.boy'
    build('town', rules, HERE / 'host.boy')
    if full:
        build('stock', rules, ROOT / 'examples/delta_run.boy')
    archive = seals()
    cases, picks, training = primary(full, archive)
    if full:
        paired, extra = diagnostic(*training, archive)

    results = reveal(cases, picks, PRIMARY, lambda i: full and i % 18 in (0, 7, 14))
    witnesses(results)
    if not full:
        print('ok  estimator, empty menu, unseen history, symbol reversal and two matched delays')
        return
    follow = reveal(paired, extra, PAIRED, lambda i: i < 2)
    ref = archive['reference']
    for stage, rows in [('trial', results), ('paired', follow)]:
        name = stage + '/results.csv'
        sha = compare(name, records(FIELDS + EXTRA, rows), ref[name])
        print(f'{stage}  {len(rows)} outcomes matched  {sha}', file=sys.stderr)
    scores = [SUMMARY, *summaries(results, 'lift'), *summaries(follow, 'local')]
    lives = list(life_records())
    compare('scores', table(scores), ref['summary.csv'])
    compare('lives', table(lives), ref['lives.csv'])
    assert table(scores, sep='\t') == (HERE / 'summary.tsv').read_text()
    print('ok  36 score rows and four post-score histories matched', file=sys.stderr)
    if show == 'questions':
        sys.stdout.write(records(FIELDS + EXTRA, results + follow, tsv=True))
    else:
        sys.stdout.write(table(lives if show == 'lives' else scores, sep='\t'))


if __name__ == '__main__':
    if not __debug__:
        sys.exit('enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', action='store_true', help='verify both complete experiments')
    parser.add_argument('--show', choices=['scores', 'questions', 'lives'])
    options = parser.parse_args()
    if options.show and not options.full:
        parser.error('--show requires --full')
    with tempfile.TemporaryDirectory(prefix='gb-attention-') as tmp:
        os.chdir(tmp)
        work = str(Path.cwd()) + os.sep
        os.environ.update(TMPDIR=work, TMP=work, TEMP=work, PYTHONDONTWRITEBYTECODE='1',
                          CLANG_MODULE_CACHE_PATH=str(Path.cwd() / 'clang'))
        try:
            run(options.full, options.show)
        finally:
            os.chdir(ROOT)
