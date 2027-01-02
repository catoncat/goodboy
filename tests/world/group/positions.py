"""Conditional two-run control for the 40-actor development town."""
from collections import Counter
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
START = '10000' * 8
EXAMPLES = HERE.parents[2] / 'examples'


def town(*args):
    data = subprocess.check_output([NATIVE / 'town', START, *map(str, args)], text=True)
    fields = data.splitlines()
    assert len(fields) == 7 and all(len(x) == 40 and set(x) <= set('01') for x in fields)
    return fields


def fit(rows, ask=False):
    text = ''.join(x + '\n' for x in rows) + ('!\n' if ask else '')
    return subprocess.check_output([NATIVE / 'groups', *'abcdef'], input=text, text=True).splitlines()


def swap(base, column, source, destination):
    arm = town(column, source, destination)
    expected = base[:-1].copy()
    value = list(expected[column])
    assert value[source] == '1' and value[destination] == '0'
    value[source], value[destination] = value[destination], value[source]
    expected[column] = ''.join(value)
    assert arm[:-1] == expected
    return arm


def compare():
    base = town()
    assert base[1] == base[3] == START
    assert base + ['!'] == (HERE / 'opening.in').read_text().splitlines()
    plan = [x.split() for x in fit(base, True) if x.startswith('try ')]
    assert len(plan) == 2 and {x[1] for x in plan} == {'1', '3'}
    chosen = {(int(x[2]), int(x[3])) for x in plan}
    assert len(chosen) == 1
    selected = chosen.pop()
    results = {}
    print('source,destination,unique,contrast,selected,forecast,field_arm,grain_arm')
    for source, s in enumerate(START):
        if s != '1':
            continue
        for dest, d in enumerate(START):
            if d != '0':
                continue
            field = swap(base, 1, source, dest)
            grain = swap(base, 3, source, dest)
            forecasts = []
            for msg in fit(base + field + grain):
                if msg.startswith('layout '):
                    forecasts = []
                if msg.startswith('predict absence if '):
                    forecasts.append(msg.split(' support ')[0].removeprefix('predict absence if '))
            correct = forecasts == ['no other b within 4']
            contrast = sum(1 for k in range(40) if k not in (source, dest)
                           and START[k] == '1' and base[-1][k] == '0'
                           and field[-1][k] == '1' and grain[-1][k] == '0')
            results[source, dest] = correct, contrast
            print(source, dest, int(correct), contrast, int((source, dest) == selected),
                  ' | '.join(forecasts), field[-1], grain[-1], sep=',', flush=True)
    assert len(results) == 256 and selected in results
    assert sum(x for x, _ in results.values()) == 240
    assert results[selected] == (True, 2) and results[0, 1] == (True, 1)
    print('selected', selected, results[selected], 'first legal', results[0, 1], file=sys.stderr)
    print('unique predictions', sum(x for x, _ in results.values()), file=sys.stderr)
    contrasts = Counter(c for _, c in results.values())
    assert contrasts == {1: 64, 2: 192}
    print('unchanged owner contrasts', sorted(contrasts.items()), file=sys.stderr)


if __name__ == '__main__':
    if not __debug__:
        sys.exit('enable assertions')
    compiler = Path(sys.argv[1] if len(sys.argv) > 1 else 'build/goodboy').resolve()
    with tempfile.TemporaryDirectory() as temp:
        NATIVE = Path(temp)
        subprocess.run([compiler, 'release', NATIVE / 'groups', EXAMPLES / 'groups.boy'],
                       check=True)
        subprocess.run([compiler, 'release', NATIVE / 'town', EXAMPLES / 'delta.boy',
                        HERE / 'trial.boy'], check=True)
        compare()
