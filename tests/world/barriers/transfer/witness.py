"""Run the three transfer worlds. Independently replay every reported path."""
from collections import Counter
from pathlib import Path
import os, re, runpy, subprocess, sys, tempfile

here = Path(__file__).resolve().parent
src = here
gb = Path(sys.argv[1] if len(sys.argv) > 1 else 'build/goodboy').resolve()
ref = runpy.run_path(str(src / 'check.py'))


def replay(text, root, moves, goal):
    fields = re.split(r'\[([\d ]+)\]', text)
    x = root
    for i, part in enumerate(fields):
        if i % 2:
            assert tuple(map(int, part.split())) == x, (text, x)
        else:
            for op in part.split():
                assert x[goal] == 0
                x = tuple(a + b for a, b in zip(x, moves[op], strict=True))
                assert min(x) >= 0, (op, x)
    return x


def verify(kind, trace, opening, moves, goal):
    def run(fragment, state=opening):
        return replay(fragment, state, moves, goal)
    if kind == 'mid':
        pair, final = trace.split(' => ')
        a, b = map(run, pair.split(' | '))
        assert a != b and a[goal] == b[goal] == 0
        sums = [i + j for i, j in zip(a, b)]
        assert all(i % 2 == 0 for i in sums)
        assert run(final, tuple(i // 2 for i in sums))[goal] > 0
    elif kind == 'double':
        path, final = trace.split(' /2 => ')
        x = run(path, tuple(2 * i for i in opening))
        assert x[goal] == 0 and all(i % 2 == 0 for i in x)
        assert run(final, tuple(i // 2 for i in x))[goal] > 0
    elif kind == 'path':
        assert run(trace)[goal] > 0
    else:
        assert kind in ('unknown', 'baseline') and not trace


def trial(folder, name, world, fields, inputs, changes, predicted):
    program = src / (name + '.boy')
    text = program.read_text()
    cols = re.findall(r'private (\w+);', text)
    ops = re.findall(r'^\s*(\w+):', text, re.M)
    assert not re.search(r'\b(when|cost|before|near)\b', text)

    def ordered(row):
        return tuple(row[fields.index(c)] for c in cols)

    moves = dict(zip(ops, map(ordered, changes), strict=True))
    opening = [ordered((*x, 0)) for x in inputs]
    tags = [''.join(map(str, x)) for x in opening]
    main = folder / 'main.boy'
    main.write_text('fn main() { each i in argc() { inspect(' + world +
                    '(16u,128u,0u),' + fields[-1] + '(0u),arg(i)); } }\n')
    exe = folder / 'probe'
    subprocess.run([gb, 'build', exe, program, here / 'witness.boy', src / 'project.boy', main],
                   env=dict(os.environ, TMPDIR=str(folder)), check=True)
    result = subprocess.check_output([exe, *tags], text=True).splitlines()
    counts = Counter()
    for x, tag, start, line in zip(inputs, tags, opening, result, strict=True):
        assert line.startswith(tag + ' ')
        body, sep, mask = line.partition(' mask=')
        kind, _, trace = body[len(tag) + 1:].partition(' ')
        assert bool(sep) == (kind in ('mid', 'double'))
        assert not sep or (mask.isdecimal() and 0 <= int(mask) < 2**len(cols))
        verify(kind, trace, start, moves, cols.index(fields[-1]))
        actual = any(y[-1] for y in ref['exhaust']((*x, 0), changes))
        assert actual == predicted(*x)
        blocked = kind == 'baseline' or int(mask or '0') > 0
        assert not (actual and blocked), ('false exclusion', name, line)
        assert actual or blocked, ('missed obstruction', name, line)
        assert actual or kind != 'path'
        counts[kind, 'reachable' if actual else 'blocked', mask] += 1
        print(name, line)
    print(name, dict(counts), file=sys.stderr)


if __name__ == '__main__':
    if not __debug__:
        sys.exit('enable assertions')
    with tempfile.TemporaryDirectory() as tmp:
        for case in ref['programs']():
            if case[0] == case[1].lower():  # Only the original sources, no generated variants.
                trial(Path(tmp), *case)
