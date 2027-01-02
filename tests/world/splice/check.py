"""Run from the repository root with python3 -B path/to/check.py."""
from collections import Counter
from itertools import chain, combinations, permutations, product
from pathlib import Path
from random import Random
from struct import iter_unpack
from subprocess import run
from tempfile import TemporaryDirectory
import os

HERE = Path(__file__).resolve().parent
N = 65536
OFFSETS = (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6, 7, -7, 8)
TABLES = (1 << (37 * 37 * 16 + 1)) - 2
FIXED = ((1 << N) - 1) << N
ALL = TABLES | FIXED


def taps(a, b, i):
    data = [(v >> ((i + d) % 16)) & 1 for d in OFFSETS for v in (a, b)]
    return [0] + data + [(i >> j) & 1 for j in range(4)]


def decode(a, b):
    return [taps(a, b, i) for i in range(16)]


def evaluate(rule, lanes):
    """Compute both the selector and the actual output one lane at a time."""
    pair, table = divmod(rule - 1, 16)
    x, y = divmod(pair, 37)
    mask = out = 0
    for i, f in enumerate(lanes):
        pick = (rule >> i if rule >= N else table >> (f[x] + 2*f[y])) & 1
        mask |= pick << i
        out |= f[1 + pick] << i
    return mask, out


# Bit r in a candidate set stands for rule ID r. Evaluate all 16 truth
# tables at each ordered pair, including duplicate taps. A fixed mask
# selects incoming at lane i in alternating runs of 2**i consecutive IDs.
COLUMNS = [sum(1 << t for t in range(16) if (t >> j) & 1).to_bytes(2, 'little')
           for j in range(4)]
MASKS = [int(('1'*s + '0'*s) * (N//(2*s)), 2) << N for s in (1 << j for j in range(16))]


def tables(f):
    blocks = [b''.join(COLUMNS[x + 2*y] for y in f) for x in (0, 1)]
    return int.from_bytes(b''.join(blocks[x] for x in f), 'little') << 1


def survivors(rows):
    if not rows or any(v < 0 or v >= N for v in chain.from_iterable(rows)):
        return 0
    pool = ALL
    for a, b, wanted in rows:
        for i, f in enumerate(decode(a, b)):
            bit = (wanted >> i) & 1
            if f[1] == f[2]:
                if f[1] != bit:
                    return 0
                continue
            incoming = tables(f) | MASKS[i]
            pool &= incoming if f[2] == bit else ~incoming
            if not pool:
                return 0
    return pool


def basis():
    # On a differing lane, the incoming center is the opposite of the
    # prior center. The remaining 31 record bits are independent. Over
    # GF(2), each selector is quadratic at most, plus any function of i.
    # Check the constant at every lane, linear terms at zero and the four
    # coordinate units, and quadratic record terms at lane zero.
    cells = [(src, d) for src in (0, 1) for d in range(16) if (src, d) != (1, 0)]
    for i in range(16):
        degree = 2 if i == 0 else 1 if i in (1, 2, 4, 8) else 0
        for size in range(degree + 1):
            for ones in combinations(cells, size):
                pair = [0, 0]
                for src, d in ones:
                    pair[src] |= 1 << ((i + d) % 16)
                if (0, 0) not in ones:
                    pair[1] |= 1 << i
                yield i, tuple(pair), tables(taps(*pair, i))


BASIS = list(basis())


def disagreement(pool):
    if pool & (pool - 1):
        for i, pair, selectors in BASIS:
            take = pool & (selectors | MASKS[i])
            if take and take != pool:
                return pair
    return None


def verify(rows, fit, pool):
    rule, other, a, b = fit
    if not pool:
        assert fit == (0, 0, 0, 0), (rows, fit)
        return 'none'
    for r in (rule, other) if other else (rule,):
        assert 0 < r < 2*N and (pool >> r) & 1, (rows, fit)
        for u, v, w in rows:
            assert evaluate(r, decode(u, v))[1] == w, (rows, fit)
    point = disagreement(pool)
    assert bool(other) == bool(point), (rows, fit, 'oracle separator', point)
    if not other:
        assert (a, b) == (0, 0), (rows, fit)
        return 'unique'
    assert 0 <= a < N and 0 <= b < N, (rows, fit)
    lanes = decode(a, b)
    assert evaluate(rule, lanes)[1] != evaluate(other, lanes)[1], (rows, fit)
    return 'ambiguous'


def code(p, q, table):
    return 1 + (37*p + q)*16 + table


def count(bits):
    return bin(bits).count('1')


def cases():
    yield ()
    for i in range(3):
        for n in (N, 2**32-1):
            row = [0, 0, 0]
            row[i] = n
            yield (tuple(row),)
    for row in product(range(4), repeat=3):
        yield (row,)
    legal = [r for r in product(range(2), repeat=3) if r[2] in r[:2]]
    yield from combinations(legal, 2)
    for w in (0, 1, 43690, 65535):
        yield ((0, 65535, w),)
    for i in range(16):
        b = 65535 - (1 << i)
        yield ((0, b, b & 0x6935),)
    yield ((0, 65534, 42),)
    yield ((0, 65535, 0), (65535, 0, 65535))
    yield ((0, 65535, 1), (0, 65535, 2))
    # A change in any of three independent neighbors must flip lane zero.
    limit = ((0, 1, 0), (2, 3, 3), (4, 5, 5), (8, 9, 9))
    yield limit
    yield from combinations(limit, 3)
    rng = Random(796)
    for teacher in (1, 2, code(1, 2, 2), code(3, 6, 6), code(31, 32, 7),
                    code(8, 36, 9), code(33, 34, 6), N + 0x9235):
        rows = []
        for _ in range(10):
            a, b = rng.randrange(N), rng.randrange(N)
            rows.append((a, b, evaluate(teacher, decode(a, b))[1]))
            if len(rows) in (1, 2, 10):
                yield tuple(rows)
    for _ in range(8):
        rows = []
        for _ in range(3):
            a, b = rng.randrange(N), rng.randrange(N)
            rows.append((a, b, evaluate(N + rng.randrange(N), decode(a, b))[1]))
        yield tuple(rows)


def probes():
    yield 1, 1
    yield N, 1
    yield N + 65535, 2
    for k in range(37):
        yield code(k, k, 8), code(0, k, 4)          # repeated tap
        yield code(k, 1, 6), code(k, 2, 9)          # equal only on differing lanes
        yield code(k, 3, 2), code(3, k, 4)          # reversed taps
        yield code(k, k, 8), code(k, k, 1)
    for p, q, t in product(range(33, 37), range(33, 37), range(16)):
        rule = code(p, q, t)
        mask = evaluate(rule, decode(0, 65535))[0]
        yield rule, N + mask
        yield rule, N + (mask ^ (1 << t))          # only one lane can separate
    rng = Random(386)
    for _ in range(64):
        yield rng.randrange(1, 21905), rng.randrange(1, 21905)


def call(exe, *args, values=(), error=None):
    data = ''.join(f'{n}\n' for n in values).encode()
    p = run([exe, *map(str, args)], input=data, capture_output=True, cwd=exe.parent, timeout=12)
    if error:
        assert p.returncode == 2 and not p.stdout and error.encode() in p.stderr, (args, p)
    else:
        assert p.returncode == 0 and not p.stderr, (args, p.stderr)
    return p.stdout


def batch(exe, mode, inputs):
    raw = call(exe, mode, values=chain([len(inputs)], chain.from_iterable(inputs)))
    result = [tuple(map(int, line.split())) for line in raw.splitlines()]
    assert len(result) == len(inputs)
    return result


def check_grid(exe):
    ids = [*range(1, 21905), *range(N, 2*N)]
    for a, b in [(0x9C35, 0x6AD2), (0x4B19, 0xB4E6)]:
        lanes = decode(a, b)
        raw = call(exe, 'grid', values=(a, b))
        assert len(raw) == 8*len(ids)
        for rule, (r, mask, value) in zip(ids, iter_unpack('<IHH', raw)):
            want = evaluate(rule, lanes)
            assert r == rule and (mask, value) == want, (a, b, rule, r, mask, value, want)
    print(f'{len(ids)} valid IDs, {2*len(ids)} mask and output comparisons')


def check_fits(exe, cli):
    groups, orders, repeats = [], [], []
    for rows in cases():
        groups.append(rows)
        if len(rows) >= 2:
            variants = permutations(rows) if len(rows) <= 4 else (rows[::-1], rows[1:] + rows[:1])
            orders.extend((rows, rev) for rev in variants if rev != rows)
            repeats.append((rows, rows + rows[:1]))
    tests = groups + [v for _, v in orders + repeats]
    inputs = [(len(rs), *chain.from_iterable(rs)) for rs in tests]
    fits = batch(exe, 'fit', inputs)
    originals = dict(zip(groups, fits))
    for (rows, variant), fit in zip(orders + repeats, fits[len(groups):]):
        assert fit == originals[rows], (rows, variant, originals[rows], fit)
    print(f'{len(orders)} reordered and {len(repeats)} duplicate-row comparisons')
    followups = []
    stats, aliases, cli_count = Counter(), 0, 0
    for rows, fit in originals.items():
        pool = survivors(rows)
        status = verify(rows, fit, pool)
        stats[status] += 1
        aliases += status == 'unique' and count(pool) > 1
        if not rows or max(chain.from_iterable(rows)) >= N:
            continue
        rule, other, a, b = fit
        fields = list(fit)
        if other:
            for r in (rule, other):
                reply = evaluate(r, decode(a, b))[1]
                fields.append(reply)
                answer = (a, b, reply)
                remaining = pool & survivors((answer,))
                assert remaining != pool and (remaining >> r) & 1, (rows, fit, reply)
                followups.append((rows + (answer,), remaining))
        expected = (' '.join(map(str, fields)) + '\n').encode()
        output = call(cli, *chain.from_iterable(rows))
        assert output == expected, (rows, output, expected)
        cli_count += 1
    print(f'{len(originals)} base fits: {dict(stats)}, {aliases} unique with aliases, {cli_count} CLI results')

    inputs = [(len(rs), *chain.from_iterable(rs)) for rs, _ in followups]
    replies = batch(exe, 'fit', inputs)
    outcomes = Counter(verify(rs, f, pool) for (rs, pool), f in zip(followups, replies))
    print(f'{len(replies)} follow-up fits: {dict(outcomes)}')


def check_answers(cli):
    # Reproduce the frozen query, independently of future query ordering.
    train, query = (0, 1, 1), (38488, 25499)
    seen, asked = decode(*train[:2]), decode(*query)
    replies = Counter(evaluate(r, asked)[1] for r in chain(range(1, 21905), range(N, 2*N))
                      if evaluate(r, seen)[1] == train[2])
    assert sum(replies.values()) == count(survivors((train,))) == 43720
    assert len(replies) == 864 and replies[38489] == 92
    rows = (train, (*query, 38489))
    pool = survivors(rows)
    assert count(pool) == replies[38489]
    fields = tuple(map(int, call(cli, *chain.from_iterable(rows)).split()))
    verify(rows, fields[:4], pool)
    assert fields[4:] == tuple(evaluate(r, decode(*fields[2:4]))[1] for r in fields[:2] if r)
    print('Single-change query admitted 864 replies. Reply 38489 retained 92 IDs.')


def check_probes(exe):
    pairs = list(probes())
    stats = Counter()
    for (r, s), fit in zip(pairs, batch(exe, 'probe', pairs)):
        assert fit[0] == r and fit[1] in (0, s), (r, s, fit)
        stats[verify((), fit, (1 << r) | (1 << s))] += 1
    print(f'{len(pairs)} direct probes: {dict(stats)}')


def check_errors(exe, cli):
    bad = [((), 'expected triples'), ((0,), 'expected triples'), ((0, 1), 'expected triples'),
           ((1, 2, 3, 4), 'expected triples'), ((0, 'x', 0), 'decimal integer'),
           ((0, 0, ''), 'decimal integer'), ((0, 0, 2**63), 'integer out of range')]
    for i, value in product(range(3), (-1, N)):
        row = [0, 0, 0]
        row[i] = value
        bad.append((row, 'expected sixteen bits'))
    for args, reason in bad:
        call(cli, *args, error=reason)
    invalid = [(r, 0, 0) for r in (0, 21905, N-1, 2*N, 2**32-1)]
    invalid += [(1, N, 0), (N, 0, N)]
    for args in invalid:
        call(exe, 'apply', values=args, error='invalid splice')
    print(f'{len(bad)} CLI diagnostics and {len(invalid)} invalid applications')
    for second in (1, 21905):
        call(exe, 'probe', values=(1, 21905, second), error='invalid splice')


def main():
    if not __debug__:
        raise SystemExit('Run without -O so assertions are enabled')
    root = Path.cwd()
    source_module = root / 'stdlib/splice.boy'
    module = source_module.read_bytes()
    source_cli = root / 'examples/estuary/teach.boy'
    cli_text = source_cli.read_bytes()
    installed = root / 'build/modules/splice.boy'
    assert installed.read_bytes() == module, 'Installed module differs from source'
    with TemporaryDirectory() as work:
        env = dict(os.environ, TMPDIR=work, TMP=work, TEMP=work, CLANG_MODULE_CACHE_PATH=work+'/cache')
        exe, cli = Path(work) / 'probe', Path(work) / 'teach'
        for target, source in [(exe, HERE / 'probe.boy'), (cli, source_cli)]:
            run([root / 'build/goodboy', 'build', target, source], check=True, env=env, cwd=work)
        assert installed.read_bytes() == source_module.read_bytes() == module
        assert source_cli.read_bytes() == cli_text
        check_fits(exe, cli)
        check_answers(cli)
        check_probes(exe)
        check_errors(exe, cli)
        check_grid(exe)


if __name__ == '__main__':
    main()
