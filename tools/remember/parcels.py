"""Independent controls and bounded exhaustive tests for the parcel contract.

Run with --record to refresh the evidence, or --emit hand [--undo] to
print a standalone Goodboy program. No search, generated code or compiler
tables are used in the handwritten controls or the shortest-suffix oracle.
"""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / 'tests/parcels.future'
INTENT = ROOT / 'tools/intent42'
MASK = (1 << 32) - 1
WEIGHTS = (1, 2, 3, 4)
POP = 'undo'
QUERY = '?'
LEFT, RIGHT = (1, 3, 2), (2, 1, 3)


def _online(undo, state, append, remove):
    stack = '''
        var depth = 0u;
        let stack = new u32[len(line)];''' if undo else ''
    push = '''
                stack[depth] = weight;
                depth = depth + 1u;''' if undo else ''
    pop = '''
            } else if code == 45u {
                if depth > 0u {
                    depth = depth - 1u;
                    let weight = stack[depth];
                    ''' + remove + '''
                }''' if undo else ''
    return '''fn main() {
    while true {
        let line = read_line();
        if eof() { break; }
        var paid = 0u;
        ''' + state + stack + '''
        each i in len(line) {
            let code = line[i];
            if code == 33u {
                print(show(paid));''' + pop + '''
            } else {
                let x = code - 48u;
                if x >= 4u { panic("bad event"); }
                let weight = x + 1u;''' + push + '''
                ''' + append + '''
            }
        }
        print(show(paid));
    }
}
'''


def hand_program(undo: bool) -> str:
    """One scalar in addition to the total, plus a stack only for undo."""
    return _online(undo, 'var mass = 0u;',
                   '''paid = paid + mass * (weight + 1u);
                mass = mass + weight;''',
                   '''mass = mass - weight;
                    paid = paid - mass * (weight + 1u);''')


def baseline_program(undo: bool) -> str:
    """Conventional frequency table with one counter per possible weight."""
    return _online(undo, 'let counts = new u32[4u];',
                   '''each j in 4u {
                    paid = paid + counts[j] * (j + 1u) * (weight + 1u);
                }
                counts[x] = counts[x] + 1u;''',
                   '''counts[weight - 1u] = counts[weight - 1u] - 1u;
                    each j in 4u {
                        paid = paid - counts[j] * (j + 1u) * (weight + 1u);
                    }''')


def nested_program(undo: bool) -> str:
    """Literal ordered pairs at each observation, only for small controls."""
    pop = '''
            } else if code == 45u {
                if depth > 0u { depth = depth - 1u; }''' if undo else ''
    return '''fn bill(weights: [u32], depth: u32) -> u32 {
    var total = 0u;
    each j in depth {
        each i in j {
            total = total + weights[i] * (weights[j] + 1u);
        }
    }
    return total;
}
fn main() {
    while true {
        let line = read_line();
        if eof() { break; }
        let weights = new u32[len(line)];
        var depth = 0u;
        each i in len(line) {
            let code = line[i];
            if code == 33u {
                print(show(bill(weights, depth)));''' + pop + '''
            } else {
                let x = code - 48u;
                if x >= 4u { panic("bad event"); }
                weights[depth] = x + 1u;
                depth = depth + 1u;
            }
        }
        print(show(bill(weights, depth)));
    }
}
'''


def check(ok, detail):
    if not ok:
        raise AssertionError(detail)


def histories(alphabet, depth):
    return [row for n in range(depth + 1) for row in product(alphabet, repeat=n)]


def total(weights):
    return sum(a * (b + 1) for i, b in enumerate(weights) for a in weights[:i]) & MASK


def suffix_total(history, suffix):
    current = list(history)
    for op in suffix:
        if op == POP:
            if current:
                current.pop()
        else:
            current.append(op)
    return total(current)


def direct(row):
    """Replay the definition from scratch for every observation."""
    stack = []
    observations = []
    for op in row:
        if op == QUERY:
            observations.append(total(stack))
        elif op == POP:
            if stack:
                stack.pop()
        else:
            stack.append(op)
    return observations + [total(stack)]


def linear(row):
    """A new parcel w adds (w + 1) times the sum of earlier weights."""
    mass = paid = 0
    stack, observations = [], []
    for op in row:
        if op == QUERY:
            observations.append(paid)
        elif op == POP:
            if stack:
                weight = stack.pop()
                mass = (mass - weight) & MASK
                paid = (paid - mass * (weight + 1)) & MASK
        else:
            paid = (paid + mass * (op + 1)) & MASK
            mass = (mass + op) & MASK
            stack.append(op)
    return observations + [paid]


def encode(row):
    # Histories in this file contain actual weights 1..4, not event codes.
    return bytes(45 if x == POP else 33 if x == QUERY else x + 47 for x in row) + b'\n'


def records(row):
    return [{'weight': x} for x in row]


def codes(row):
    return [x - 1 for x in row]


def factor_identity(c, plan):
    """Check the complete integer identity underlying both online methods."""
    add = list(WEIGHTS)
    read = [w + 1 for w in WEIGHTS]
    for i, j in product(range(4), repeat=2):
        expected = total((i + 1, j + 1))
        generated = sum(u * v for u, v in zip(plan['add'][i], plan['read'][j], strict=True))
        check(c.m[i][j] == expected == add[i] * read[j] == generated, (i, j, generated))
    return dict(pairs=16, hand_add=add, hand_read=read, generated_add=plan['add'],
                generated_read=plan['read'],
                induction=[
                    'The empty prefix has total T = 0 and mass M = 0.',
                    'For every previous a and next w the fee is a*(w+1). Distributing '
                    'over any prefix gives T_new = T + M*(w+1), then M_new = M+w.',
                    'For nonempty undo, subtract the last weight w from mass first, '
                    'then subtract restored_mass*(w+1) from total. Empty undo is identity.',
                    'All equalities use only addition, subtraction and multiplication, '
                    'so remain valid modulo 2^32 for every history length.'])


def check_sparks(c):
    histories3 = histories(WEIGHTS, 3)
    alphabet = (POP,) + WEIGHTS if c.undo else WEIGHTS
    suffixes = histories(alphabet, 4)
    # Materialize every column independently from ordered pairs. This includes
    # push-pop cancellations and pops on an empty stack, with no pruning.
    answers = {h: [suffix_total(h, s) for s in suffixes] for h in histories3}
    distances = Counter()
    for a, b in combinations(histories3, 2):
        first = None
        for s, x, y in zip(suffixes, answers[a], answers[b], strict=True):
            if x != y and first is None:
                first = len(s)
        # The finite test alone cannot prove unrestricted equivalence. At
        # each old prefix, equal totals and masses suffice for all pushes.
        # Coefficients 2 and 3 distinguish any nonzero mass difference mod
        # 2^32. A pop after a push merely restores an earlier state.
        x, y, same = a, b, True
        for _ in range(4 if c.undo else 1):
            if (total(x), sum(x) & MASK) != (total(y), sum(y) & MASK):
                same = False
                break
            x, y = x[:-1], y[:-1]
        got = c.spark(codes(a), codes(b))
        check((first is None) == same == got['equivalent'], (a, b, first, same, got))
        check(got.get('steps') == first, (a, b, first, got))
        if first is not None:
            suffix = tuple(POP if s == POP else s['weight'] for s in got['shortest'])
            check(len(suffix) == first and all(op in alphabet for op in suffix), (a, b, got))
            x, y = suffix_total(a, suffix), suffix_total(b, suffix)
            check(x != y and tuple(got['left']) == (x,) and tuple(got['right']) == (y,),
                  (a, b, suffix, got, x, y))
        distances['equivalent' if same else str(first)] += 1
    pairs = sum(distances.values())
    check(len(histories3) == 85 and pairs == 3570, (len(histories3), pairs))
    return dict(histories=len(histories3), pairs=pairs, max_suffix=4,
                suffixes_per_pair=len(suffixes), comparisons=pairs * len(suffixes),
                distance=dict(sorted(distances.items())))


def check_cli(c, directory):
    file = directory / 'check.future'
    file.write_text(c.source)
    pair = ''.join(json.dumps(records(h)) + '\n' for h in (LEFT, RIGHT))
    p = subprocess.run([sys.executable, '-B', ROOT/'tools/goodboy-future', 'spark', file],
                       input=pair, text=True, capture_output=True, check=True, timeout=15)
    result = json.loads(p.stdout)
    expected = c.spark(codes(LEFT), codes(RIGHT))
    check(result == json.loads(json.dumps(expected)), (result, expected))
    if c.undo:
        check(result.get('steps') == 2 and result['shortest'] == [POP, {'weight': 1}]
              and result['left'] == [12] and result['right'] == [10], result)
    else:
        check(result['equivalent'], result)
    return result


def controls(c, plan, compile_program, directory, compiler, short):
    rows = short + histories(WEIGHTS + (QUERY,) + ((POP,) if c.undo else ()), 4)
    if c.undo:
        rows.extend((h + (QUERY, POP, QUERY, 1, QUERY)) for h in (LEFT, RIGHT))
        rows.append((POP, POP, QUERY, 4, POP, POP, QUERY))
    traces = [direct(row) for row in rows]
    for row, trace in zip(rows, traces, strict=True):
        check(linear(row) == trace, (row, trace, linear(row)))
    data = b''.join(map(encode, rows))
    out = ''.join(f'{value}\n' for trace in traces for value in trace).encode()
    # Closed-form overflow check. Avoid a large quadratic control run.
    n = 22000
    wrap = (4,) * n + (QUERY,) + ((POP, QUERY) if c.undo else ())
    sizes = [n, n - 1, n - 1] if c.undo else [n, n]
    target = [10 * size * (size - 1) & MASK for size in sizes]
    check(linear(wrap) == target, target)
    extra = ''.join(f'{value}\n' for value in target).encode()
    programs = {
        'nested': nested_program(c.undo), 'histogram': baseline_program(c.undo),
        'hand': hand_program(c.undo), 'future': compile_program(c, plan),
        'future_histogram': compile_program(c, plan, reference=True),
    }
    source, app = directory/'main.boy', directory/'app'
    for name, text in programs.items():
        source.write_text(text)
        subprocess.run([compiler, 'build', app, source], check=True, timeout=60)
        feed, wanted = (data, out) if name == 'nested' else (data + encode(wrap), out + extra)
        trial = subprocess.run([app], input=feed, capture_output=True, timeout=20)
        check(trial.returncode == 0 and trial.stdout == wanted and not trial.stderr,
              (name, trial.returncode, trial.stderr[:200], trial.stdout[-80:], wanted[-80:]))
        for bad in (b'4\n', b'/\n') + (() if c.undo else (b'-\n',)):
            p = subprocess.run([app], input=bad, capture_output=True, timeout=5)
            check(p.returncode == 2 and b'bad event' in p.stderr, (name, bad, p))
    return dict(traces=len(rows), observations=sum(map(len, traces)),
                stream_sha256=sha256(data).hexdigest(), answers_sha256=sha256(out).hexdigest(),
                overflow=dict(count=n, weight=4, expected=target, excluded=['nested']),
                sources={key: sha256(value.encode()).hexdigest() for key, value in programs.items()})


def verify(compiler):
    sys.path.insert(0, str(INTENT))
    from future import Contract, synth, compile_program

    text = CONTRACT.read_text()
    short = histories(WEIGHTS, 6)
    check(len(short) == 5461, len(short))
    files = (CONTRACT, Path(__file__).resolve(), INTENT/'future.py', INTENT/'front.py',
             ROOT/'tools/goodboy-future')
    results = dict(files={str(p.relative_to(ROOT)): sha256(p.read_bytes()).hexdigest() for p in files},
                   compiler=subprocess.check_output([compiler, '--version'], text=True).strip(),
                   weights=list(WEIGHTS), histories=len(short), max_length=6,
                   example=dict(left=LEFT, right=RIGHT, total=[total(LEFT), total(RIGHT)],
                                mass=[sum(LEFT), sum(RIGHT)]), cases={})
    with TemporaryDirectory(prefix='gb-parcel-') as tmp:
        folder = Path(tmp)
        for undo in (False, True):
            c = Contract(text.replace('allow append', 'allow append, undo') if undo else text)
            for h in short:
                answer = total(h)
                obs, future = c.summary(codes(h))
                check(obs == (answer,) and linear(h) == [answer], (h, answer, obs))
                check(tuple(future) == tuple(sum(h) * (w+1) & MASK for w in WEIGHTS), h)
            plan = synth(c)
            results['cases']['undo' if undo else 'append'] = dict(
                spark=check_cli(c, folder), exhaustive=check_sparks(c),
                identity=factor_identity(c, plan),
                kept_codes=plan['kept'], stack_classes=plan['stack_classes'] if undo else None,
                verified=controls(c, plan, compile_program, folder, compiler, short))
    return results


def report(results):
    yield f"{results['compiler']} | parcels with weights 1..4, u32 totals"
    yield f"{results['histories']} append histories through length 6 agree with nested pairs and one mass counter"
    yield "All 16 pair fees equal both factorizations over the integers, with modular induction in parcels.json"
    yield "Weights [1, 3, 2] and [2, 1, 3] both have total 16 and mass 6"
    for name, case in results['cases'].items():
        e, v = case['exhaustive'], case['verified']
        yield f"{name} spark {json.dumps(case['spark'], sort_keys=True)}"
        yield (f"{name} {e['pairs']} pairs x {e['suffixes_per_pair']} continuations through "
               f"length 4 = {e['comparisons']} comparisons, distances {e['distance']}")
        yield (f"{name} {v['traces']} traces, {v['observations']} outputs per program, "
               f"{len(v['sources'])} programs, future counters {len(case['kept_codes'])}, "
               f"hand counter 1, histogram counters 4, plus total")
        yield f"{name} overflow checked after {v['overflow']['count']} appends on all linear programs"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, default=ROOT/'build/goodboy')
    parser.add_argument('--record', action='store_true')
    parser.add_argument('--emit', choices=('hand', 'histogram', 'nested'))
    parser.add_argument('--undo', action='store_true')
    args = parser.parse_args()
    if args.emit:
        fn = {'hand': hand_program, 'histogram': baseline_program, 'nested': nested_program}[args.emit]
        print(fn(args.undo), end='')
        return
    if args.undo:
        parser.error('--undo applies to --emit. Verification always checks both contracts.')
    results = verify(args.compiler.resolve())
    log = '\n'.join(report(results)) + '\n'
    if args.record:
        dst = ROOT/'evidence/memory'
        dst.mkdir(exist_ok=True, parents=True)
        (dst/'parcels.json').write_text(json.dumps(results, indent=2, sort_keys=True) + '\n')
        (dst/'parcels.log').write_text(log)
    print(log, end='')


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    main()
