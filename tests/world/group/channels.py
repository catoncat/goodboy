"""Feed synthetic world observations to the unchanged binary learner."""
from pathlib import Path
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
root = here.parents[2]
gb = Path(sys.argv[1] if len(sys.argv) > 1 else root / 'build/goodboy').resolve()


def rows(lines):
    for line in lines:
        *masks, answers = line.split()
        assert len(masks) == len(answers) == 40
        for i, y in enumerate(answers):
            x = ''.join(str((int(masks[(i+j) % 40]) >> k) & 1) for k in range(6) for j in range(40))
            yield x + y


def run(exe, *args, data=""):
    return subprocess.check_output([exe, *args], text=True, input=data).splitlines()


def measure(truth, predictions):
    assert len(predictions) == len(truth)
    wrong = sum(y[-1] == p == '1' for y, p in zip(truth, predictions))
    missed = sum(y[-1] == p == '0' for y, p in zip(truth, predictions))
    return wrong, missed


def trial(folder, name, rules):
    source = folder / 'scenario.boy'
    source.write_text(rules)
    exe = folder / 'readout'
    subprocess.run([gb, 'release', exe, source, here/'channels.boy'], check=True)
    probes = run(exe)
    assert len(probes) in (8, 23)
    validation = list(rows(run(exe, 'check')))
    held = list(rows(run(exe, 'test')))
    questions = [x[:-1] for x in validation + held]
    scores = []
    for selected in (probes[:7], probes):
        train = list(rows(selected))
        transcript = '\n'.join([str(len(train)), *train, *questions, ''])
        *report, done, predictions = run(folder/'learn', data=transcript)
        assert done == 'frozen'
        first = measure(validation, predictions[:len(validation)])
        second = measure(held, predictions[len(validation):])
        scores.append(second)
        print(name, 'layouts', len(selected), 'check', first, 'test', second)
    print('  tests', [tuple(line.split()[1:3]) for line in report if line.startswith('test ')])
    if name in ('base', 'wide'):
        radius = 4 if name == 'base' else 5
        offsets = {40+i for i in range(1, radius+1)} | {80-i for i in range(1, radius+1)}
        assert {int(line.split()[1]) for line in report} == offsets
        assert all(line.split()[4] == '1' and line.split()[1] == line.split()[2] for line in report)
    assert bool(sum(first)) == (name in ("wage", "union"))
    return len(probes), scores


if __name__ == '__main__':
    if not __debug__:
        sys.exit('enable assertions')
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        src = (root/'examples/delta.boy').read_text()
        subprocess.run([gb, 'release', folder/'learn', root/'examples/filters.boy'], check=True)
        print('Pairs count claims unsupported by the analyzer, then missed proofs.')
        for name, rules, count, errors in (
            ('base', src, 8, [0, 0]),
            ('wide', src.replace('near 4u', 'near 5u'), 8, [0, 0]),
            ('wage', ''.join(x for x in src.splitlines(True) if 'Split when ' not in x), 23, [763, 398]),
            ('union', (root/'examples/delta_union.boy').read_text(), 8, [43, 43]),
        ):
            assert trial(folder, name, rules) == (count, [(v, 0) for v in errors])
