"""Generate two new size distributions after a release binary has been frozen.

Use the digest of that binary as the public random seed. Leave the shared oracle
and clocks unmodified. Tests and answers live outside the timed executables.
"""
import argparse
import hashlib
import json
from pathlib import Path
import random
import runpy
from v3_blind import run, report


def inputs(binary, upstream):
    digest = hashlib.sha256(binary.read_bytes()).hexdigest()
    rng = random.Random(int(digest, 16))
    ref = runpy.run_path(str(upstream/'engine/oracle.py'))['answer']
    cases = {}
    sizes = (Path(__file__).resolve().parents[1]/'tests/sizes.txt').read_text()
    for entry in sizes.splitlines():
        job, *limits = entry.split()
        for name, lo, hi in [('small', 0.27, 0.61), ('large', 1.04, 1.23)]:
            dims = [max(1, int(int(n)*rng.uniform(lo, hi))) for n in limits]
            # Each additional level doubles the number of live nodes.
            if job == 'trees':
                dims[0] = rng.choice([10, 11, 12] if name == 'small' else [14, 15])
            args = ' '.join(map(str, dims))
            queries = [f'{job} {rng.getrandbits(32)} {args}' for _ in range(4)]
            cases[f'{job}-{name}'] = [(q, ref(q)) for q in queries]
    assert len(cases) == 40
    return {'binary_sha256': digest, 'cases': cases}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--upstream', type=Path, required=True)
    p.add_argument('--clock', type=Path, required=True)
    p.add_argument('--programs', type=Path, nargs=2, required=True)
    p.add_argument('--directory', type=Path, required=True)
    a = p.parse_args()
    out = a.directory
    out.mkdir(parents=True, exist_ok=True)
    programs = [path.resolve() for path in a.programs]
    generated = inputs(programs[0], a.upstream)
    (out/'fresh-cases.json').write_text(json.dumps(generated, indent=1)+'\n')
    measured = run(generated['cases'], a.clock.resolve(), programs)
    (out/'fresh.json').write_text(json.dumps(measured, indent=1)+'\n')
    report(measured)
    failures = [(job, name) for job, table in measured.items()
                for name, runs in table.items() if any('error' in r for r in runs)]
    if failures:
        raise SystemExit(f'Comparison incomplete for {failures}')
