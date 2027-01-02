"""Compute least deadline for each question allowance, then judge an opaque policy."""
from functools import lru_cache
from pathlib import Path
import csv
import os
import select
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
# Slots carrying ink that fluoresces under each lamp. Slot indices are zero-based.
LIGHTS = (("1357", "2367", "4567", "0356", "0345"),
          ("1357", "2367", "", "0145", "0347"),
          ("023", "147", "1256", "037", "0567"))
EXPOSURE = (1, 1, 1, 2, 2)
COATS = (3, 4, 2, 3, 2, 4, 3, 2)

def lights(profile):
    return [frozenset(map(int, s)) for s in LIGHTS[profile]]

def minima(n, profile):
    spectra = lights(profile)
    @lru_cache(None)
    def cost(slots, allowance):
        if not slots:
            return 0
        best = min(COATS[k] + cost(slots - {k}, allowance) for k in slots)
        if allowance:
            for ink, price in zip(spectra, EXPOSURE):
                yes, no = slots & ink, slots - ink
                if yes and no:
                    best = min(best, price + max(cost(b, allowance-1) for b in (yes, no)))
        return best
    return [cost(frozenset(range(n)), k) for k in range(n)]

def oracle(n, profile, deadline):
    return next((k for k, t in enumerate(minima(n, profile)) if t <= deadline), -1)

def seal():
    # Pairs differ only by an input/action permutation and renaming.
    with (HERE / 'cases.tsv').open('x') as f:
        idx = 0
        for n, profile in ((6, 0), (8, 1), (7, 2)):
            thresholds = sorted(set(minima(n, profile)))
            for t in [thresholds[0]-1, *thresholds]:
                for permute in (0, 1):
                    idx += 1
                    print(f'A{idx:02}', oracle(n, profile, t), n, profile, t, permute,
                          sep='\t', file=f)

def validate(exe, n, profile, time, permute, damaged, known):
    # Expose only answers to questions. Do not pass the damaged position.
    traced, transcript, asked, left = [], [], 0, time
    suffix = ('spot-', 'lamp-', 'glow', 'dark') if not permute else ('S', 'Q', 'ash', 'jade')
    spot, lamp, yes, no = suffix
    verbs = {'do '+spot+str(k): ('coat', k) for k in range(n)}
    verbs.update({'ask '+lamp+str(k): ('test', k) for k in range(5)})
    with subprocess.Popen([str(exe)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, bufsize=0) as p:
        try:
            while True:
                if not select.select([p.stdout], [], [], 5)[0]:
                    raise AssertionError("controller failed to flush")
                line = p.stdout.readline().decode().rstrip('\n')
                assert line and line == known.setdefault(tuple(transcript), line)
                traced.append(line)
                if line == 'done':
                    assert damaged is None
                    tail, err = p.communicate(timeout=5)
                    assert p.returncode == 0 and not tail and not err
                    break
                move, k = verbs[line]
                transcript.append(line)
                if move == 'coat':
                    left -= COATS[k]
                    if damaged == k:
                        damaged = None
                else:
                    asked += 1
                    left -= EXPOSURE[k]
                    reply = yes if damaged in lights(profile)[k] else no
                    transcript.append(reply)
                    p.stdin.write((reply+'\n').encode())
                assert left >= 0, traced
        finally:
            if p.poll() is None:
                p.kill()
    return asked

def check(tool):
    checked = situations = unsolved = 0
    with tempfile.TemporaryDirectory(dir=HERE) as scratch:
        tmp = Path(scratch)
        os.environ['TMPDIR'] = scratch
        for ident, want, *argv in csv.reader((HERE / 'cases.tsv').read_text().splitlines(), delimiter='\t'):
            n, profile, deadline, permute = map(int, argv)
            assert int(want) == oracle(n, profile, deadline)
            code = tmp / (ident+'.boy')
            p = subprocess.run([tool, 'plan', code, HERE / 'model.boy', '--', *argv],
                               capture_output=True, text=True, timeout=30)
            checked += 1
            if int(want) < 0:
                assert p.returncode == 3 and not code.exists(), (ident, p.returncode, p.stderr)
                unsolved += 1
                continue
            assert p.returncode == 0 and code.is_file(), (ident, p.returncode, p.stderr)
            exe = tmp / ident
            subprocess.run([tool, 'release', exe, code], check=True, timeout=30)
            known = {}
            observed = [validate(exe,n,profile,deadline,permute,bad,known) for bad in range(n)]
            assert max(observed) == int(want), (ident, observed)
            situations += n
    print(f'checked {checked} cases, {situations} initial states, {unsolved} impossible')

if __name__ == '__main__':
    if sys.argv[1] == '--seal':
        seal()
    else:
        check(sys.argv[1])
