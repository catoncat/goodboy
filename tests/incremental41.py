"""Black-box rebuild checks. Run with python3 -B tests/incremental41.py /path/to/goodboy."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

MASK = 0xffffffff


def run(argv, cwd, code=0, error='', output=None):
    result = subprocess.run(argv, cwd=cwd, text=True, input='', capture_output=True, timeout=40)
    failed = result.returncode <= 0 if code is None else result.returncode != code
    if (failed or (code is None and not result.stderr)
            or error not in result.stderr or (output is not None and result.stdout != output)):
        raise AssertionError(f'{argv} exited {result.returncode}: {result.stdout!r} {result.stderr!r}')
    return result


def exercise(cc, root):
    project = root/'edited project'
    project.mkdir()
    main, lib = project/'main.boy', project/'other file.boy'
    app, saved = project/'bin'/'program', root/'old application'
    builds = rejects = 0

    def build(source, helper='', reverse=False, reject=None):
        nonlocal builds, rejects
        main.write_text(source)
        files = [main]
        if helper:
            lib.write_text(helper)
            files.append(lib)
        if reverse:
            files.reverse()
        args = [cc, 'build', app, *files]
        if reject is None:
            run(args, project)
            builds += 1
        else:
            previous = app.read_bytes()
            run(args, project, code=None, error=reject)
            if app.read_bytes() != previous:
                raise AssertionError('failed rebuild replaced the last executable')
            rejects += 1

    def check(output, args=(), code=0, error=''):
        run([app, *args], root, output=output, code=code, error=error)

    # Same declarations, including a quoted sequence resembling generated C.
    # Equal-width edits, value swaps and an old value returning are intentional.
    stream = [(17, 17, 1234567890), (29, 17, 1234567890), (17, 29, 1234567890),
              (0, MASK, 9223372036854775807), (256, 257, -9223372036854775808),
              (17, 17, 1234567890)]
    for index, (a, b, wide) in enumerate(stream):
        build(f'''
fn bump(x: [u32], d: u32) -> u32 {{ x[0u] = x[0u] + d; return x[0u]; }}
fn main() {{
    let state = new u32[1u];
    print("7u 1.5 91LL / 23u + 42u");
    print(show(join(bump(state, {a}u), bump(state, {b}u))));
    print(show({wide}));
}}
''', 'fn join(x: u32, y: u32) -> u32 { return 37u * x + y; }')
        want = f'7u 1.5 91LL / 23u + 42u\n{(38*a + b) & MASK}\n{wide}\n'
        check(want)
        if index == 0:
            shutil.copy2(app, saved)
            first = want

    # Mutate both a caller and its callee, then reverse the file list. Reject
    # an inconsistent pair even after a successful build of the old signature.
    original = 'fn main() { print(show(eval(6u, 3u))); }'
    binary = 'fn eval(x: u32, y: u32) -> u32 { return x - y; }'
    single = 'fn eval(x: int) -> int { return x * 3; }'
    build(original, binary)
    check('3\n')
    build(original, single, reject='expects 1')
    check('3\n')
    build(original, binary.replace('x - y', 'x + y'), reverse=True)
    check('9\n')
    build(original.replace('6u, 3u', '6'), single)
    check('18\n')
    for expr, why in [('1u << 32u', 'shift count'), ('4294967296u', 'out of range'),
                      ('9223372036854775808', 'out of range'), ('1u + 2', 'expected u32')]:
        build('fn main() { if false { print(show(' + expr + ')); } }', reject=why)
        check('18\n')

    # Exercise both paths through the same code after multiple value-only edits.
    for divisor, shift, position, expected in [(3, 1, 0, 8), (6, 3, 0, 16), (4, 31, 0, 2147483648)]:
        build(f'''
fn main() {{
    let row = new u32[1u];
    let i = u32(parse(arg(0u)));
    row[0u] = (12u / ({divisor}u - i)) << ({shift}u + i);
    print(show(row[{position}u + i]));
}}
''')
        check(f'{expected}\n', args=('0',))
        check('', args=(str(divisor),), code=2, error='division by zero')
        check('', args=('1',), code=2, error='shift count' if shift == 31 else 'index out of bounds')

    for divisor, shift, at, error in [(5, 3, 0, ''), (0, 3, 0, 'division by zero'),
                                      (5, 32, 0, 'shift count'), (5, 3, 1, 'index out of bounds')]:
        build(f'''
fn test(d: u32, k: u32, i: u32) -> u32 {{
    let row = new u32[1u];
    row[0u] = (77u / d) << k;
    return row[i];
}}
fn main() {{ print(show(test({divisor}u, {shift}u, {at}u))); }}
''')
        check('' if error else '120\n', code=2 if error else 0, error=error)

    # The inferred key range and producer constants must track edits together.
    for factor, delta, bits in [(3, 17, 29), (19, 5, 23), (29, 3, 31)]:
        build(f'''
fn ordered(x: u32, n: u32) -> u32 {{
    rank keys, ids by i in n {{
        x = x * {factor}u + {delta}u;
        yield x >> {bits}u;
    }}
    each i in n {{ x = x * 113u + keys[ids[i]] + ids[i]; }}
    return x;
}}
fn main() {{
    each i in argc() {{ print(show(ordered(314159u, u32(parse(arg(i)))))); }}
}}
''')
        sizes = (0, 3, 65, 3073)
        answers = []
        for n in sizes:
            x, keys = 314159, []
            for _ in range(n):
                x = (x * factor + delta) & MASK
                keys.append(x >> bits)
            for i in sorted(range(n), key=keys.__getitem__):
                x = (113*x + keys[i] + i) & MASK
            answers.append(f'{x}\n')
        check(''.join(answers), args=map(str, sizes))

    # Rename a function and update its caller in another file. Reject legacy
    # declarations without disturbing the last working pair.
    for name, value in [('first', 8), ('other', 9)]:
        caller = f'fn main() {{ print(show({name}(u32(parse(arg(0u)))))); }}'
        helper = f'fn {name}(x: u32) -> u32 {{ return x + {value}u; }}'
        build(caller, helper)
        check(f'{value + 3}\n', args=('3',))
    for body, extra in [('job legacy(x) { return x + 5u; }', ''),
                        (caller, helper + '\nstatic U legacy(U x) { return x + 5u; }')]:
        build(body, extra, reject="expected 'fn'")
        files = [main, lib] if extra else [main]
        run([cc, 'check', *files], project, code=None, error="expected 'fn'")
        check('12\n', args=('3',))

    # Neither snapshot may depend on a project path or mutable shared constants.
    detached = root/'new application'
    shutil.copy2(app, detached)
    shutil.rmtree(project)
    run([saved], root, output=first)
    run([detached, '3'], root, output='12\n')
    print(f'{builds} rebuilds, {rejects} atomic rejections, 2 detached executables passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler', type=Path)
    opts = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='goodboy-rebuild-') as folder:
        exercise(opts.compiler.resolve(), Path(folder))
