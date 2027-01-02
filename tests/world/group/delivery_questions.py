"""Find an observation that distinguishes the two kinds of town."""
from itertools import combinations, islice
from pathlib import Path
import subprocess
import sys
import tempfile

from channels import gb, run
from delivery_witness import subset

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parents[2] / "examples"


def readouts(tmp, driver=gb):
    # Keep the native channel adapter and replace only its input generator.
    head, marker, _ = (HERE/"channels.boy").read_text().partition("fn main()")
    assert marker
    source = tmp/"views.boy"
    source.write_text(head + """
fn main() {
    let x = new u32[40u];
    each k in argc() {
        let row = arg(k);
        if len(row) != 40u { panic("invalid opening"); }
        each i in 40u { x[i] = row[i] - 33u; }
        print(readout(x));
    }
}
""")
    for name in ("delta", "delta_union"):
        exe = tmp/name
        subprocess.run([driver, "release", exe, EXAMPLES/(name+".boy"), source], check=True)
        yield exe


def compare(exes, cases):
    # One printable ASCII byte per six-bit mask. Pass arguments directly.
    args = [''.join(chr(33+v) for v in masks) for masks in cases]
    a, b = [run(exe, *args) for exe in exes]
    assert len(a) == len(b) == len(args)
    assert all(len(s) == 40 and set(s) <= set('01') for s in a+b)
    return a, b


def pairs():
    for i, j in combinations(range(40), 2):
        for x in range(6):
            for y in range(6):
                masks = [0]*40
                masks[i], masks[j] = 1 << x, 1 << y
                yield masks


def main(tmp):
    exes = list(readouts(tmp))
    for i in range(40):
        cases = [[0]*i + [k] + [0]*(39-i) for k in range(64)]
        a, b = compare(exes, cases)
        assert a == b, i
    print("All 40 x 64 one-site probes agree at every actor, including empty repeats.")

    a, b = compare(exes, [subset(k) for k in range(64)])
    different = [k for k in range(64) if a[k][25] != b[k][25]]
    minimal = [k for k in different if not any(j != k and j & k == j for j in different)]
    assert len(different) == 10 and set(minimal) == {26, 23}
    assert (a[26][25], b[26][25]) == ('0', '1')
    print('10 differences for actor 25, inclusion-minimal subsets', minimal)
    print('field at 25 and coin plus oven at 26: prior exclusion becomes open')

    if '--pairs' in sys.argv:
        todo, count = pairs(), 0
        while batch := list(islice(todo, 96)):
            a, b = compare(exes, batch)
            assert a == b, count
            count += len(batch)
        assert count == 28080
        print('All', count, 'two-site, two-switch probes agree at every actor.')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('enable assertions')
    with tempfile.TemporaryDirectory() as d:
        main(Path(d))
