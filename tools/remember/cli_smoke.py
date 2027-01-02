"""Exercise both memory CLI entry points on small local examples."""
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

TOOLS = Path(__file__).resolve().parents[1]
CLI = TOOLS / 'goodboy-memory'
FUTURE = TOOLS / 'goodboy-future'
CONTRACT = """stream items(weight: 1..3)
allow append, undo
observe total, length
total = sum a.weight * (b.weight + 1) for a,b in items where a before b
"""
SPEC = """def make():
    def query(word):
        return len(word) + sum(word)
    def step(previous, symbol):
        return (), 1 + symbol
    return 2, query, (), step, 'optional extra'
"""


def call(*command, stdin='', error=None):
    p = run(command, text=True, input=stdin, capture_output=True, timeout=60)
    if error is None and p.returncode == 0:
        return p.stdout
    if error is not None and p.returncode > 0 and error in p.stderr:
        return
    raise AssertionError((command, p.returncode, p.stdout, p.stderr))


def verify(folder, source):
    state = json.loads((folder / 'state.json').read_bytes())
    assert state['input']['sha256'] == sha256(source.read_bytes()).hexdigest()
    for key, name in [('binary', 'program'), ('source', 'program.boy')]:
        data = (folder / name).read_bytes()
        assert sha256(data).hexdigest() == state['artifact'][key]
    assert state['artifact']['observations'] >= state['checks'] > 0
    return state


def smoke(root):
    source = root / 'tiny contract.future'
    source.write_text(CONTRACT)
    built = root / 'contract output'
    call(CLI, 'build', source, built)
    state = verify(built, source)
    assert state['orders'] == 1 and len(state['plan']['project']) == 1
    assert (built / 'source.future').read_bytes() == source.read_bytes()
    a, b = {'weight': 2}, {'weight': 3}
    ops = ['undo', '?', a, b, '?', 'undo', '?', a, '?', 'undo', 'undo']
    observations = json.loads(call(FUTURE, 'run', built, stdin=json.dumps(ops) + '\n'))
    assert observations == [dict(total=t, length=n) for t, n in [(0, 0), (8, 2), (0, 1), (6, 2), (0, 0)]]
    call(CLI, 'build', source, built, error='already exists')
    assert verify(built, source) == state
    source.write_text(CONTRACT.replace('append, undo', 'append').replace('total, length', 'total'))
    alternate = root / 'five'
    call(CLI, 'build', source, alternate, '--orders', '5')
    assert len(verify(alternate, source)['plan']['costs']) == 5
    assert call(alternate / 'program', stdin='01!2\n') == '3\n15\n'

    spec = root / 'trusted example.py'
    spec.write_text(SPEC)
    for method in ('finite', 'tree', 'runs', 'min-runs', 'delay', 'min-delay', 'upper', 'lower'):
        flags = [] if method == 'finite' else ['--method', method]
        if method in ('finite', 'tree'):
            flags.append('--blocks')
        folder = root / method
        call(CLI, 'infer', spec, folder, *flags)
        meta = verify(folder, spec)
        assert meta['method'] == method and meta['fit']['status'] == 'certified'
        assert meta['blocks']['used'] == ('--blocks' in flags)
        assert call(folder / 'program', stdin='\n010111\n0\n') == '0\n10\n1\n'

    # A unary alphabet has no shared block layout. Ordinary emission is valid.
    spec.write_text(SPEC.replace('return 2,', 'return 1,'))
    unary = root / 'single'
    call(CLI, 'infer', spec, unary, '--blocks')
    metadata = verify(unary, spec)
    assert not metadata['blocks']['used'] and metadata['blocks']['reason']
    assert call(unary / 'program', stdin='000\n') == '3\n'

    rejected = root / 'rejected'
    call(CLI, 'infer', spec, rejected, '--method', 'lower', '--blocks', error='--blocks requires')
    assert not rejected.exists()
    # Quadratic growth cannot be certified by a finite repeated-run model.
    spec.write_text('def make():\n    return 1, lambda w: len(w)**2, 0, lambda n,x: (n+1,2*n+1)\n')
    call(CLI, 'infer', spec, rejected, '--method', 'runs', error='did not certify')
    assert not rejected.exists()
    # A constant-zero machine agrees with step and the first queries. The
    # independent short-word comparisons must still reject this bad oracle.
    spec.write_text('def make():\n    return 2, lambda w: int(w == (1,0,1)), 0, lambda q,c: (0,0)\n')
    call(CLI, 'infer', spec, rejected, error='query and step disagree')
    assert not rejected.exists()
    source.write_text(CONTRACT.replace(' + 1', ' // 0'))
    call(CLI, 'build', source, rejected, error='division by zero')
    assert not rejected.exists() and not list(root.glob('.goodboy-memory-*'))
    print('Verified both coordinate orders, query and undo, eight inference methods, '
          'shared blocks, fallback, artifact hashes and failed builds')


if __name__ == '__main__':
    with TemporaryDirectory(prefix='gb-memory-smoke-') as folder:
        smoke(Path(folder))
