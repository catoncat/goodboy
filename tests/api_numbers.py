"""Check the Goodboy numbers API in development and release builds."""
import argparse
from pathlib import Path
import subprocess
import tempfile

API = """
fn main() {
    let a = new f64[6u];
    let b = new f64[6u];
    each i in 6u { a[i] = f64(i + 1u); b[i] = f64(i); }
    if argc() > 0u {
        let mode = arg(0u);
        if mode == "a" { let bad = matmul(a, b, 3u, 3u, 2u); }
        if mode == "b" { let bad = matmul(a, b, 2u, 3u, 3u); }
        if mode == "big" { let empty = new f64[0u]; let bad = matmul(empty, empty, 65536u, 0u, 65536u); }
        if mode == "grid" { moore(new bool[0u], 65536u, 65536u, 0u, 0u, 0u); }
        return;
    }
    let c = matmul(a, b, 2u, 3u, 2u);
    each i in len(c) { print(show(int(c[i]))); }
    let same = matmul(a, a, 2u, 3u, 2u);
    a[0u] = f64(-1);
    print(show(int(same[0u])));
    let empty = new [f64][1u];
    let z = matmul(empty[0u], empty[0u], 2u, 0u, 2u);
    print(show(len(z)));
    print(show(int(z[3u])));
    let cells = new bool[6u];
    let shared = cells;
    cells[1u] = true;
    moore(cells, 3u, 2u, 1u, 4u, 1u);
    each i in len(shared) { print(show(u32(shared[i]))); }
}
"""

def invoke(args, **kw):
    return subprocess.run(args, capture_output=True, text=True, timeout=65, **kw)

def good(args, **kw):
    result = invoke(args, **kw)
    if result.returncode:
        raise RuntimeError(f'{args}: {result.stderr[-1000:]}')
    return result.stdout

def api(compiler, tmp):
    src, app = tmp/'api.boy', tmp/'api'
    src.write_text(API)
    for mode in ('build', 'release'):
        good([compiler, mode, app, src])
        out = good([app]).splitlines()
        if out != '16 22 34 49 22 4 0 0 1 0 1 1 1'.split():
            raise ValueError(f'wrong numeric library results: {out}')
        for arg in ('a', 'b', 'big', 'grid'):
            result = invoke([app,arg])
            if result.returncode != 2 or 'dimensions' not in result.stderr:
                raise ValueError((mode, arg, result))
    bad = (('let c = matmul(a, b,', 'let c = matmul(new u32[6u], b,'),
           ('let shared = cells;', 'let shared = cells; moore(a, 3u, 2u, 0u, 1u, 2u);'))
    for orig,wrong in bad:
        src.write_text(API.replace(orig, wrong))
        result = invoke([compiler, 'check', src])
        if not result.returncode or 'expected [' not in result.stderr:
            raise ValueError(result)
    print('matmul and moore: both builds, non-square and zero dimensions, aliasing, 4 traps and 2 diagnostics')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler', type=Path, nargs='?',
                        default=Path(__file__).resolve().parents[1]/'build/goodboy')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        api(args.compiler.resolve(), Path(tmp))
