"""Exercise the optimizer as a language feature, including opaque operations."""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CC = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'build/goodboy').resolve()
MASK = 2**32 - 1
FACTORS = (0, 1, 3, 31, 0x80000001, MASK)

PROGRAM = """
fn count(a: [u32], n: u32) -> u32 {
    a[0u] = a[0u] + 1u;
    return n;
}

fn series(x: u32, n: u32, factor: u32) -> u32 {
    let called = new u32[1u];
    let c = 5u * 3u;
    let bits = 12u + 9u;
    rank k, p by i in n {
        x = (x + 7u) * c - x - 2u;
        yield (x >> bits);
    }
    fold h from count(called, x) by j in count(called, n) times count(called, factor) {
        n = 0u;
        factor = 1u;
        yield count(called, k[p[j]] + j);
    }
    return h ^ called[0u];
}
fn effects(x: u32, n: u32) -> u32 {
    let r = new u32[1u];
    rank k, p by i in n {
        x = x * 3u + 1u + (count(r, 7u) * 0u);
        yield x >> 23u;
    }
    return r[0u];
}
fn alias(x: u32, y: u32) -> u32 {
    rank k, p by i in 8u {
        x = y * 9u + x + 5u;
        yield x >> 17u;
    }
    return x;
}
fn main() {
    while true {
        let line = read_line();
        if eof() { break; }
        let seed = u32(parse(line));
        let n = u32(parse(read_line()));
        each i in argc() { print(show(series(seed, n, u32(parse(arg(i)))))); }
        print(show(effects(seed, n)));
        print(show(alias(seed, n)));
    }
}
"""


def invoke(*args, data='', code=0):
    result = subprocess.run(args, input=data, text=True, capture_output=True, timeout=30)
    if result.returncode != code:
        raise AssertionError((args, result.returncode, result.stderr[:1200]))
    return result.stdout


def cases():
    inputs, values = [], []
    for seed in (0, 1, 65539, MASK):
        for n in [*range(16), 33, 257, 2049, 65537]:
            inputs.append(f'{seed}\n{n}\n')
            x = seed
            keys = []
            for _ in range(n):
                x = (14*x + 103) & MASK
                keys.append(x >> 21)
            keys.sort()
            for factor in FACTORS:
                h = x
                for i, k in enumerate(keys):
                    h = (h*factor + k + i) & MASK
                values.append(h ^ (n+3))
            values.append(n)
            values.append((seed + 8*(9*n + 5)) & MASK)
    return ''.join(inputs), values


def main():
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp)/'algebra.boy'
        src.write_text(PROGRAM)
        emitted = invoke(CC, 'emit', src)
        assert emitted.count('RC_PROVEN_AFFINE(') == 1
        assert emitted.count('RC_PROVEN_RANK_WITH(') == 2
        assert emitted.count('RC_FOLD_WITH(') == 1
        data, values = cases()
        for mode in ('build', 'release'):
            app = Path(tmp)/'app'
            invoke(CC, mode, app, src)
            out = invoke(app, *map(str, FACTORS), data=data)
            assert out == ''.join(f'{n}\n' for n in values)
        for test in (
                'fold a by i in 2 times 3u { yield i; }',
                'fold a by i in 2u times true { yield 1u; }',
                'fold a by i in 2u times 3u { return 0u; yield 0u; }',
                'fold a by i in 2u times 3u { yield a; }'):
            src.write_text('fn main() {' + test + '}')
            invoke(CC, 'check', src, code=1)
        print(f'recurrences: {len(values)} program results per build, including effectful and multi-variable controls')
    assert invoke(CC,'run', ROOT/'examples/standings.boy','--','Moe','9','Rae','17','Cal','9') == '1. Rae  17\n2. Moe  9\n3. Cal  9\n'
    assert invoke(CC,'run', ROOT/'examples/numeral.boy','--','2','110101') == '53\n'


if __name__ == '__main__':
    main()
