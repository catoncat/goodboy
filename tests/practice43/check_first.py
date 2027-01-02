"""Run from the repository root with python3 -B tests/practice43/check_first.py.

Use all five untouched first-round judges. Also test controllers against the
same histories, and execute the silent products whose judge only reads source.
"""
from itertools import product
import os
from pathlib import Path
import runpy
from shlex import quote
import shutil
import subprocess
import sys
import tempfile

ROOT = Path.cwd()
GB = ROOT/'build/goodboy'
COURSE = ROOT/'evidence/practice43/course.mem'
FIRST = ROOT/'tests/practice43/first'


def run(*cmd, data='', status=0, timeout=30):
    p = subprocess.run(cmd, input=data, capture_output=True, text=True, timeout=timeout)
    if p.returncode != status:
        raise AssertionError((cmd, p.returncode, p.stderr[-1500:], p.stdout[-500:]))
    return p.stdout


def script(path, body):
    path.write_text('#!/bin/sh\nset -eu\n' + body + '\n')
    path.chmod(0o700)
    return path


def solver(tool, folder, model):
    # The same guided entry point as plan, compiled once for judges that
    # consume a model-specific solver instead of the public driver.
    text = run(tool, 'emit', '--read-experience', COURSE).strip()
    if not (text.isascii() and text.isdigit() and len(text) == 30):
        raise AssertionError('bad memory')
    action = GB.with_name('action.boy')
    shape = run(GB.with_name('goodboy-cc'), '--experience-shape', action, model)
    entry = folder/'entry.boy'
    entry.write_text(shape + 'fn main() -> int { return ap_guided(false,"' + text + '"); }\n')
    exe = folder/'solver'
    run(tool, 'release', exe, action, GB.with_name('experience.boy'), entry, model)
    return exe


def reject(cmd):
    eof = run(*cmd, status=2)
    bad = run(*cmd, data='not-an-instrument-reading\n', status=2)
    assert eof == bad and eof.splitlines()[-1].startswith('ask ') and 'done' not in eof.splitlines()


def check(name, tool, tmp):
    # Some judges create their temporary directory beside the source.
    # Copy only their original inputs and scripts into disposable storage.
    folder = tmp/name
    folder.mkdir()
    judge = folder/('oracle.py' if name == 'silent' else 'judge.py')
    model = folder/'model.boy'
    cases = folder/'cases.tsv'
    for f in (judge, model, cases):
        shutil.copyfile(FIRST/name/f.name, f)
    rows = [line.split('\t') for line in cases.read_text().splitlines()]
    options = [tool]
    if name == 'holdB':
        options += ['--plans']
    if name in ('fair', 'pressure', 'silent'):
        synth = solver(tool, folder, model)
        options = [synth] if name == 'silent' else [
            '--goodboy', tool, '--synth' if name == 'fair' else '--solver', synth]
    run(sys.executable, '-IB', judge, *options, timeout=180)
    oracle = runpy.run_path(str(judge))
    live = folder/'live'
    run(tool, 'controller', live, model)
    failed = runs = bad = 0
    for k, row in enumerate(rows):
        if name in ('holdA', 'holdB'):
            key, value, *args = row
            expected = int(value)
        else:
            args = row
            if name == 'fair':
                lens, deadline, digits = row
                ticks, order = int(deadline), tuple(map(int, digits))
                expected = oracle['optimum'](lens, oracle['ALL'], False, ticks, order)[0]
            elif name == 'pressure':
                cart = oracle['Oracle'](row[0])
                expected = cart.minimum(cart.start, cart.limit)
            else:
                n, ticks, order = int(row[0]), int(row[1]), row[2]
                path = oracle['solve'](n, order)
                expected = 0 if len(path) <= ticks else None
        cmd = [live, *args]
        source, binary = folder/f'check{k}.boy', folder/f'check{k}'
        if expected in (-1, None):
            assert run(*cmd, status=3) == ''
            if failed == 0:
                run(tool, 'plan', source, model, '--', *args, status=3)
                assert not source.exists()
            failed += 1
            continue
        if (not bad and expected > 0) or name == 'silent':
            run(tool, 'plan', source, model, '--', *args)
            run(tool, 'release', binary, source)
            if expected > 0:
                reject(cmd)
                reject([binary])
                bad += 4
        if name == 'holdA':
            n, profile, deadline, permute = map(int, args)
            # Its original validate() expects a zero-argument executable.
            bound = script(folder/'bound', 'exec ' + ' '.join(quote(str(x)) for x in cmd))
            known = {}
            assert max(oracle['validate'](bound, n, profile, deadline, permute, i, known)
                       for i in range(n)) == expected
            runs += n
        elif name == 'holdB':
            oracle['validate'](cmd, expected, *map(int, args))
            runs += len(oracle['HISTORIES'])
        elif name == 'silent':
            intended = ['do ' + oracle['NAMES'][a] for a in path] + ['done']
            for x, y in product(range(n), repeat=2):
                if min(x, y) != 0:
                    continue
                position = {(x, y)}
                for a in path:
                    position = oracle['step'](n, position, a)
                    assert position
                assert position == {(n - 2, n - 2)}
                assert run(*cmd).splitlines() == run(binary).splitlines() == intended
                runs += 1
        else:
            if name == 'pressure':
                scripts = (cart.script(s) for s in sorted(cart.start))
            else:
                scripts = (oracle['script'](lens, ticks, order, p, tint)
                           for p, tint in product(range(9), range(3)))
            for replies, intended in scripts:
                observed = run(*cmd, data=''.join(s+'\n' for s in replies))
                assert observed.splitlines() == intended, (name, k, observed, intended)
                runs += 1
    assert failed and runs and (bad or name == 'silent')
    return len(rows), len(rows)-failed, failed, runs, runs, bad


def main():
    if not __debug__:
        raise RuntimeError('run without Python -O')
    with tempfile.TemporaryDirectory(prefix='goodboy-first-') as temp:
        d = Path(temp)
        os.environ['TMPDIR'] = temp
        # Existing judges invoke plan/controller as usual. Leave release and
        # emit untouched, including unusual characters in filesystem paths.
        gb = quote(str(GB))
        mem = quote(str(COURSE))
        tool = script(d/'guided', f'''case "$1" in
  plan|controller) command=$1; shift; exec {gb} "$command" --memory {mem} "$@" ;;
  *) exec {gb} "$@" ;;
esac''')
        print('family cases feasible impossible plan_runs controller_runs rejected_inputs', flush=True)
        totals = []
        for name in ('holdA', 'holdB', 'pressure', 'fair', 'silent'):
            values = check(name, tool, d)
            totals.append(values)
            print(name, *values, flush=True)
        print('total', *(sum(col) for col in zip(*totals)), flush=True)


if __name__ == '__main__':
    main()
