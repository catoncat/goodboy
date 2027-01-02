"""Check changes of unit without changing any physical event.

With the 031adf2 compiler, pass --measure to see 12, 9 and 10 of the
18 zeros proved. A cut needs two warp bundles present even though it
spends just one. Repricing alone can also leave a raw bundle overpriced.
The revised test requires all 18 in each spelling, including five where
the input stocks can be large enough separately but never together.
"""

from itertools import product
import os
from pathlib import Path
from string import Template
import subprocess
import sys
from tempfile import TemporaryDirectory


def can_weave(raw, beam, spool):
    # Before the first cut, each bundle is unused, on the beam or on the spool.
    # The cut needs two of each, including the warp left on the loom.
    return any(beam + split.count("B") >= 2 and spool + split.count("S") >= 2
               for split in product("-BS", repeat=raw))


def measure(compiler, units, cases):
    y, w, f = units
    source = Template(Path(__file__).with_name("loom.boy.in").read_text())
    with TemporaryDirectory() as tmp:
        src = Path(tmp) / "loom.boy"
        exe = Path(tmp) / "loom"
        src.write_text(source.substitute(y=y, w=w, f=f, two_w=2 * w, two_f=2 * f))
        subprocess.run([compiler, "build", exe, src], cwd=tmp, check=True,
                       env=dict(os.environ, TMPDIR=tmp))
        rows = subprocess.check_output([exe], cwd=tmp, text=True).splitlines()
    if len(rows) != len(cases) or set(rows) - {"0", "1"}:
        raise AssertionError((units, rows))
    return {case for case, bit in zip(cases, rows) if bit == "1"}


def main(compiler):
    cases = list(product(range(5), range(3), range(3)))
    empty = {s for s in cases if not can_weave(*s)}
    # Two raw bundles can meet either threshold alone. Three cover the
    # consumptions. Four also cover the guard that overlaps one input.
    joint = {s for s in empty if s[0] + s[1] >= 2 and s[0] + s[2] >= 2}
    reference = None
    for units in [(1, 1, 1), (7, 2, 3), (2, 7, 3)]:
        proved = measure(compiler, units, cases)
        if proved - empty:
            raise AssertionError(f"{units} ruled out reachable cloth at {sorted(proved - empty)}")
        if proved != empty and "--measure" not in sys.argv:
            raise AssertionError((units, "missing proofs", sorted(empty - proved)))
        if reference is None:
            reference = proved
        kept = proved & reference
        print(f"units {units}  zeros {len(proved)}/{len(empty)}  "
              f"joint {len(proved & joint)}/{len(joint)}  "
              f"retained {len(kept)}/{len(reference)}  "
              f"joint retained {len(kept & joint)}/{len(reference & joint)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
